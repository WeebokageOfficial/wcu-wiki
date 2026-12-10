"""Chat authoring integration and Edge handler tests. No paid/live API calls."""
import asyncio
import json
from urllib.parse import urlparse, parse_qs
from playwright.async_api import async_playwright, expect
from test_ui import API, ADMIN, BASE, BROWSER, setup, open_manager

class EditingAPI(API):
 def __init__(self):super().__init__(ADMIN);self.revision=0
 async def handle(self,route):
  req=route.request;u=urlparse(req.url);query=parse_qs(u.query)
  if req.method=='PATCH' and u.path=='/rest/v1/wiki_entries':
   slug=query['slug'][0].removeprefix('eq.');expected=query.get('updated_at',[None])[0]
   entry=next((e for e in self.rows if e['slug']==slug),None)
   self.calls.append(('PATCH',u.path,query))
   if not entry or (expected and entry['updated_at']!=expected.removeprefix('eq.')):
    return await route.fulfill(status=406,content_type='application/json',body=json.dumps({'code':'PGRST116','message':'Zero matching rows'}))
   self.revision+=1;entry.update(req.post_data_json);entry['updated_at']=f'2026-12-10T12:00:{self.revision:02d}Z'
   return await route.fulfill(content_type='application/json',body=json.dumps(entry))
  return await super().handle(route)

async def test_ui(browser):
 api=EditingAPI();ctx,page,errors,_=await setup(browser,api)
 requests=[];reply={'message':'Ich habe die Hintergrundgeschichte ergänzt.','draft':None};failure=None
 async def model(route):
  requests.append(route.request.post_data_json)
  if failure:return await route.fulfill(status=503,content_type='application/json',body=json.dumps({'error':failure}))
  return await route.fulfill(content_type='application/json',body=json.dumps(reply))
 await ctx.route('**/functions/v1/wiki-assistant',model)
 await page.goto(BASE+'/#/wiki/rohan-nakamura',wait_until='networkidle')
 await page.locator('[data-ai-edit]').click();await expect(page.locator('#ai-dialog')).to_be_visible()
 original=json.loads(json.dumps(api.rows[0]))
 draft=await page.evaluate('WikiStore.fromRow('+json.dumps(original)+')')
 draft['summary']='New history <script>alert(1)</script>';draft['image']='https://evil.example/ignored.png'
 reply['draft']=draft
 await page.locator('#ai-instruction').fill('Add this backstory to Rohan.');await page.locator('#ai-send').click()
 await expect(page.locator('#ai-status')).to_contain_text('Entwurf bereit')
 assert api.rows[0]['summary']==original['summary']
 await expect(page.locator('#ai-preview')).to_contain_text(draft['summary'])
 assert await page.locator('#ai-preview script, #ai-preview img').count()==0
 await page.locator('[data-ai-version="before"]').click();await expect(page.locator('#ai-preview')).to_contain_text(original['summary'])
 await page.locator('[data-ai-version="draft"]').click()
 await page.locator('#ai-files').set_input_files({'name':'new-notes.txt','mimeType':'text/plain','buffer':b'New canon: Rohan learned this as a child.'})
 await expect(page.locator('#ai-attachments')).to_contain_text('new-notes.txt')
 draft['sections'].append({'heading':'New background','content':'This is source-backed.'})
 await page.locator('#ai-instruction').fill('Use the notes too.');await page.locator('#ai-send').click()
 await expect(page.locator('#ai-preview')).to_contain_text('New background')
 assert len(requests[-1]['history'])==2 and requests[-1]['sources'][0]['text'].startswith('New canon:')
 # A service error retains the message, sources and existing draft.
 failure='Der KI-Editor ist noch nicht aktiviert.'
 await page.locator('#ai-instruction').fill('A follow-up that should survive an error');await page.locator('#ai-send').click()
 await expect(page.locator('#ai-status')).to_contain_text('noch nicht aktiviert')
 await expect(page.locator('#ai-instruction')).to_have_value('A follow-up that should survive an error')
 await expect(page.locator('#ai-preview')).to_contain_text('New background')
 failure=None
 # Closing/reopening keeps an unpublished draft in this tab.
 await page.locator('[data-ai-close]').click();await page.locator('[data-ai-edit]').click()
 await expect(page.locator('#ai-preview')).to_contain_text('New background')
 await page.locator('#ai-publish').click();await expect(page.locator('#ai-status')).to_contain_text('Artikel veröffentlicht')
 assert api.rows[0]['summary']==draft['summary'] and api.rows[0]['image_url']==original['image_url']
 assert any('updated_at' in q for m,path,q in api.calls if m=='PATCH')
 await page.locator('#ai-undo').click();await expect(page.locator('#ai-status')).to_contain_text('wiederhergestellt')
 assert api.rows[0]['summary']==original['summary']
 # A stale draft cannot overwrite newer changes.
 await page.locator('#ai-instruction').fill('Please change it again.');await page.locator('#ai-send').click()
 await expect(page.locator('#ai-status')).to_contain_text('Entwurf bereit')
 api.rows[0]['updated_at']='2026-12-10T14:00:00Z';api.rows[0]['summary']='A concurrent edit'
 await page.locator('#ai-publish').click();await expect(page.locator('#ai-status')).to_contain_text('inzwischen geändert')
 assert api.rows[0]['summary']=='A concurrent edit'
 await page.set_viewport_size({'width':390,'height':844})
 assert await page.evaluate('document.querySelector("#ai-dialog").scrollWidth <= innerWidth')
 await page.locator('[data-ai-close]').click()
 # New article from natural language, with a clarification before a draft.
 await open_manager(page);await page.locator('[data-ai-new]').click()
 reply['draft']=None;reply['message']='Zu welcher Geschichte gehört der Charakter?'
 await page.locator('#ai-instruction').fill('Create a page for a new character.');await page.locator('#ai-send').click()
 await expect(page.locator('#ai-messages')).to_contain_text('Zu welcher Geschichte')
 await expect(page.locator('#ai-publish')).to_be_disabled()
 reply['draft']={**draft,'slug':'chat-created','title':'Chat-created character','summary':'A new character from the supplied notes.'}
 await page.locator('#ai-instruction').fill('Possessed Mind. Here are the details.');await page.locator('#ai-send').click()
 await expect(page.locator('#ai-status')).to_contain_text('Entwurf bereit')
 await page.locator('#ai-publish').click();await expect(page.locator('#ai-status')).to_contain_text('Artikel veröffentlicht')
 assert any(e['slug']=='chat-created' for e in api.rows)
 # Signing out closes the assistant and removes its conversation contents.
 await page.evaluate('db.auth.signOut()')
 await expect(page.locator('#ai-dialog')).not_to_be_visible()
 await expect(page.locator('#ai-messages')).to_be_empty()
 assert not errors,errors
 await ctx.close()
 # Public visitors never get AI authoring controls.
 ctx,page,errors,_=await setup(browser,API())
 await page.goto(BASE+'/#/wiki/rohan-nakamura',wait_until='networkidle')
 await expect(page.locator('[data-ai-edit], [data-manager-ai], #ai-dialog')).to_have_count(0)
 await ctx.close()

async def test_handler(browser):
 page=await browser.new_page();await page.goto(BASE+'/tests/')
 results=await page.evaluate("""async()=>{
 const {createHandler}=await import('/supabase/functions/wiki-assistant/handler.js');
 const {STORY_IDS}=await import('/supabase/functions/shared/draft-schema.js');
 const assert=(test,label)=>{if(!test)throw new Error(label)};
 const row={slug:'rohan-nakamura',title:'Rohan',subtitle:'Traveller',category:'character',stories:['curse-of-isekai'],universe_code:'Prime',aliases:[],summary:'Before',infobox:{Status:'Alive'},sections:[{heading:'History',content:'Before'}],image_url:'https://images.example/current.png',updated_at:'version-1'};
 const draft={slug:row.slug,title:'Rohan',subtitle:'Traveller',category:'character',stories:row.stories,universeCode:'Prime',aliases:[],summary:'Revised',infobox:[{key:'Status',value:'Alive'}],sections:[{heading:'History',content:'Revised'}]};
 let user={email:'weegepie420@gmail.com',email_confirmed_at:'confirmed',app_metadata:{providers:['google']}};
 let target={slug:row.slug,createNew:false,message:'Editing Rohan'};
 let authStatus=200,providerStatus=200,modelDraft=draft,outputStatus='completed',refusal=false,timeout=false,calls=[],providerBody;
 const env={SUPABASE_URL:'https://project.supabase.co',SUPABASE_ANON_KEY:'public-key',GEMINI_API_KEY:'server-only-secret'};
 const fakeFetch=async(url,init={})=>{
  calls.push({url,method:init.method||'GET'});
  if(url.endsWith('/auth/v1/user'))return Response.json(user,{status:authStatus});
  if(url.includes('/rest/v1/wiki_entries?'))return Response.json(url.includes('slug=eq.')?[row]:[{slug:row.slug,title:row.title,stories:row.stories}]);
  if(url.includes('generativelanguage.googleapis.com')){
   if(timeout)throw new DOMException('Timed out','TimeoutError');
   providerBody=JSON.parse(init.body);
   if(providerBody.generationConfig.responseJsonSchema.properties.greetings)return Response.json({candidates:[{finishReason:'STOP',content:{parts:[{text:JSON.stringify({greetings:['Hallo, neue Geschichte!','Bereit für neue Ideen?','Lass uns schreiben!']})}]}}]});
   if(providerBody.generationConfig.responseJsonSchema.properties.createNew)return Response.json({candidates:[{finishReason:'STOP',content:{parts:[{text:JSON.stringify(target)}]}}]});
   return Response.json({candidates:[{finishReason:refusal?'SAFETY':(outputStatus==='completed'?'STOP':'MAX_TOKENS'),content:{parts:[{text:JSON.stringify({message:'Draft ready',draft:modelDraft})}]}}]},{status:providerStatus});
  }
  throw new Error('Unexpected fetch: '+url);
 };
 const handler=createHandler(env,fakeFetch);
 const body={slug:row.slug,baseUpdatedAt:row.updated_at,instruction:'Add a new detail',history:[],draft:null,sources:[],defaults:{}};
 const send=async(changes={},headers={Authorization:'Bearer token',Origin:location.origin})=>{
  calls=[];const request=new Request('https://project.supabase.co/functions/v1/wiki-assistant',{method:'POST',headers:{...headers,'Content-Type':'application/json'},body:JSON.stringify({...body,...changes})});Object.defineProperty(request,'headers',{value:new Headers({...headers,'Content-Type':'application/json'})});const response=await handler(request);return {status:response.status,body:await response.json()};
 };
 let result=await send();assert(result.status===200,'valid admin draft');assert(result.body.draft.image===row.image_url,'image preserved');
 assert(providerBody.generationConfig.responseMimeType==='application/json' && !!providerBody.generationConfig.responseJsonSchema,'structured stateless response');
 assert(!JSON.stringify(providerBody).includes('server-only-secret'),'secret excluded from prompt');
 assert(!calls.some(c=>c.method!=='GET'&&!c.url.includes('generativelanguage.googleapis.com')),'generation does not write database');
 assert(providerBody.generationConfig.maxOutputTokens===16000,'bounded output');
 result=await send({slug:null,baseUpdatedAt:null,general:true,character:'teto'});assert(result.status===200&&result.body.baseEntry.slug===row.slug,'general resolves existing article');
 assert(JSON.parse(providerBody.contents[0].parts[0].text).currentArticle.summary===row.summary,'general loads complete article before editing');
 assert(providerBody.systemInstruction.parts[0].text.includes('persona is Teto'),'Teto persona');
 target={slug:null,createNew:false,message:'Which Rohan?'};result=await send({slug:null,baseUpdatedAt:null,general:true});assert(result.status===200&&result.body.draft===null&&result.body.message==='Which Rohan?','ambiguous target asks question');
 target={slug:'invented',createNew:false,message:'Bad'};result=await send({slug:null,baseUpdatedAt:null,general:true});assert(result.status===502,'unlisted target rejected');
 result=await send({mode:'greeting',character:'miku',instruction:null,history:null});assert(result.status===200&&result.body.greetings.length===3,'Gemini greeting without article inputs');
 assert(!calls.some(c=>c.url.includes('/rest/'))&&providerBody.generationConfig.maxOutputTokens===2048,'greeting bounded and needs no article reads');
 result=await send({mode:'greeting',character:'rohan'});assert(result.status===400,'greeting character validation');
 result=await send({language:'id'});assert(result.status===200&&providerBody.systemInstruction.parts[0].text.includes('in Indonesian'),'selected response language');
 result=await send({language:'unsupported'});assert(result.status===400&&!calls.some(c=>c.url.includes('generativelanguage.googleapis.com')),'invalid language rejected before paid call');
 result=await send({},{});assert(result.status===401&&!calls.length,'missing token rejected');
 authStatus=401;result=await send();assert(result.status===401&&calls.length===1,'invalid token rejected before provider');authStatus=200;
 for(const email of ['other@gmail.com','weeegepie420@gmail.com','gradygadroen@gmail.com']){user.email=email;result=await send({email:'weegepie420@gmail.com'});assert(result.status===403&&calls.length===1,'exact admin enforced')}
 user.email='weegepie420@gmail.com';user.app_metadata.providers=['email'];result=await send();assert(result.status===403,'Google required');user.app_metadata.providers=['google'];
 result=await send({baseUpdatedAt:'stale'});assert(result.status===409&&!calls.some(c=>c.url.includes('generativelanguage.googleapis.com')),'stale generation blocked');
 result=await send({instruction:''});assert(result.status===400,'blank input rejected');
 result=await send({sources:[{name:'a.txt',text:'a'.repeat(80001)}]});assert(result.status===400,'source limit');
 result=await send({}, {Authorization:'Bearer token',Origin:'https://unrelated.example'});assert(result.status===403&&!calls.length,'origin restriction');
 modelDraft=null;result=await send();assert(result.status===200&&result.body.draft===null,'clarification');
 modelDraft={...draft,slug:'some-other-entry'};result=await send();assert(result.status===502,'immutable slug');
 modelDraft={...draft,stories:['invented-story']};result=await send();assert(result.status===502,'story validation');
 modelDraft=draft;providerStatus=429;result=await send();assert(result.status===429,'rate limit reported');providerStatus=200;
 outputStatus='incomplete';result=await send();assert(result.status===502,'incomplete output rejected');outputStatus='completed';
 refusal=true;result=await send();assert(result.status===422,'refusal reported');refusal=false;
 timeout=true;result=await send();assert(result.status===504,'timeout reported');timeout=false;
 delete env.GEMINI_API_KEY;result=await send();assert(result.status===503&&!calls.some(c=>c.url.includes('generativelanguage.googleapis.com')),'missing key clear error');
 assert(STORY_IDS.length===7,'story schema');
 return 'PASS: Edge auth, exact admin, Google, origins, bounds, stale data, structured output, no writes, no leaked key, clarification/refusal/errors';
 }""")
 print(results)
 await page.close()

async def test_missing_module(browser):
 ctx,page,errors,_=await setup(browser,API(ADMIN))
 await ctx.route('**/supabase/functions/shared/draft-schema.js',lambda route:route.fulfill(status=404,content_type='text/html',body='Missing deployment file'))
 await page.goto(BASE+'/#/wiki/rohan-nakamura',wait_until='networkidle')
 await page.locator('[data-ai-edit]').click()
 await expect(page.locator('#toast')).to_contain_text('Editor-Dateien konnten nicht geladen werden')
 await expect(page.locator('#ai-dialog')).to_have_count(0)
 assert not errors,errors
 await ctx.close()

async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path=BROWSER,args=['--no-sandbox'])
  await test_handler(browser);await test_ui(browser);await test_missing_module(browser);await browser.close()
 print('PASS: AI chat, follow-up, attachments, before/draft preview, escaped output, explicit publication, image preservation, undo, stale edit protection, creation, mobile, signout, public access.')
if __name__=='__main__':asyncio.run(main())
