"""Browser integration tests using the real Supabase JS client and mocked HTTP APIs.
No writes to live Supabase. Run with a local server; see README.md.
"""
import asyncio
import base64
import json
import os
import time
from urllib.parse import urlparse, parse_qs, unquote
from playwright.async_api import async_playwright, expect

BASE=os.environ.get('WCU_TEST_URL','http://localhost:8091')
BROWSER=os.environ.get('WCU_BROWSER','/opt/brave.com/brave/brave')
ADMIN='weegepie420@gmail.com'
PROJECT='https://rdngnlxqphidchfhhgrb.supabase.co'
IMAGE=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=')

def row(slug,title,category='character',story='curse-of-isekai'):
 return dict(id=slug,slug=slug,title=title,aliases=[title+' Alias'],category=category,stories=[story],universe_code='2501',subtitle='Subtitle',image_url='',infobox={'Status':'Alive'},summary='Rohan Nakamura visits Birmingham. <img src=x onerror=alert(1)>',sections=[{'heading':'History','content':'Rohan Nakamura meets Test Hero.'}],updated_at='2026-12-09T12:00:00Z')

def session(email):
 user={'id':'11111111-1111-4111-8111-111111111111','aud':'authenticated','role':'authenticated','email':email,'email_confirmed_at':'2026-01-01T00:00:00Z','app_metadata':{'provider':'google','providers':['google']},'user_metadata':{}}
 enc=lambda v:base64.urlsafe_b64encode(json.dumps(v).encode()).decode().rstrip('=')
 token=enc({'alg':'HS256','typ':'JWT'})+'.'+enc({'sub':user['id'],'email':email,'role':'authenticated','exp':int(time.time())+3600})+'.signature'
 return dict(access_token=token,refresh_token='test-refresh',expires_at=int(time.time())+3600,expires_in=3600,token_type='bearer',user=user)

class API:
 def __init__(self,email=None,empty=False):
  self.session=session(email) if email else None
  self.rows=[] if empty else [row('rohan-nakamura','Rohan Nakamura'),row('birmingham','Birmingham','location'),row('test-hero','Test Hero','character','miku-reborn')]
  self.calls=[];self.fail_read=False;self.fail_upload=False;self.fail_image_save=False
 async def handle(self,route):
  req=route.request;u=urlparse(req.url);path=unquote(u.path);q=parse_qs(u.query);method=req.method
  self.calls.append((method,path,q))
  async def respond(data,status=200,headers=None):await route.fulfill(status=status,content_type='application/json',body=json.dumps(data),headers=headers or {})
  if method=='OPTIONS':return await respond({})
  if path=='/auth/v1/user':return await respond(self.session['user'] if self.session else {},200 if self.session else 401)
  if path=='/auth/v1/logout':self.session=None;return await respond({})
  if path.startswith('/storage/v1/object/public/'):
   return await route.fulfill(body=IMAGE,content_type='image/png')
  if path.startswith('/storage/v1/object/'):
   return await respond({'error':'Storage unavailable','message':'Storage unavailable'},503) if self.fail_upload else await respond({'Key':path.split('/object/')[1]})
  if path!='/rest/v1/wiki_entries':return await respond({'message':'Unexpected API '+path},404)
  slug=q.get('slug',[''])[0].removeprefix('eq.')
  if method=='GET':
   if self.fail_read:return await respond({'message':'Database unavailable'},404)
   start=int(q.get('offset',['0'])[0]);limit=int(q.get('limit',['500'])[0]);data=sorted(self.rows,key=lambda r:r['slug'])[start:start+limit]
  elif method=='POST':
   incoming=req.post_data_json;incoming=incoming if isinstance(incoming,list) else [incoming];data=[]
   for item in incoming:
    found=next((x for x in self.rows if x['slug']==item['slug']),None)
    if found:
     if 'ignore-duplicates' in req.headers.get('prefer',''):continue
     return await respond({'message':'Duplicate slug'},409)
    item={**item,'id':item['slug'],'updated_at':'2026-12-09T13:00:00Z'};self.rows.append(item);data.append(item)
  elif method=='PATCH':
   patch=req.post_data_json
   if self.fail_image_save and set(patch)=={'image_url'}:return await respond({'message':'Cannot save image URL'},503)
   data=[]
   for item in self.rows:
    if item['slug']==slug:item.update(patch);data.append(item)
  elif method=='DELETE':
   data=[x for x in self.rows if x['slug']==slug];self.rows=[x for x in self.rows if x['slug']!=slug]
  else:raise AssertionError(method)
  if 'application/vnd.pgrst.object+json' in req.headers.get('accept',''):
   return await respond(data[0]) if len(data)==1 else await respond({'message':'Expected one row'},406)
  await respond(data)

async def setup(browser,api,language="de"):
 ctx=await browser.new_context(viewport={'width':1440,'height':1000},reduced_motion='reduce')
 if language is not None:await ctx.add_init_script('localStorage.setItem("wcu-language",'+json.dumps(language)+');')
 if api.session:await ctx.add_init_script('localStorage.setItem("sb-rdngnlxqphidchfhhgrb-auth-token",'+json.dumps(json.dumps(api.session))+');')
 await ctx.route(PROJECT+'/**',api.handle)
 page=await ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 seeds=[];page.on('request',lambda r:seeds.append(r.url) if '/seed-data.js' in r.url else None)
 return ctx,page,errors,seeds

async def open_manager(page):
 await page.locator('#login').click();await page.locator('[data-manager]').click()
 await expect(page.locator('#manager-dialog')).to_be_visible()

async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path=BROWSER,args=['--no-sandbox'])
  # Public routing, hyperlinking, no hardcoded fallback, pagination, themes.
  api=API();ctx,page,errors,seeds=await setup(browser,api)
  await page.goto(BASE+'/?page=rohan-nakamura',wait_until='networkidle')
  await expect(page.locator('h1')).to_have_text('Rohan Nakamura')
  assert '#/wiki/rohan-nakamura' in page.url
  await expect(page.locator('[data-edit], #entry-upload')).to_have_count(0)
  assert not seeds
  assert await page.locator('.article-body script, .article-body img').count()==0
  assert await page.locator('.article-body .wiki-link').count()>0
  await page.locator('.toc a').click();await page.wait_for_url('**/*section=0')
  await page.locator('#search-open').click();await page.locator('#search').fill('Test Hero Alias')
  await page.locator('#search-results a').click();await expect(page.locator('h1')).to_have_text('Test Hero')
  for theme in ['rohan','miku','teto','grace']:
   await page.locator(f'[data-theme-choice="{theme}"]').click()
   await expect(page.locator('html')).to_have_attribute('data-theme',theme)
  await page.reload(wait_until='networkidle');await expect(page.locator('html')).to_have_attribute('data-theme','grace')
  await page.goto(BASE+'/#category=location&story=curse-of-isekai',wait_until='networkidle')
  await expect(page.locator('.article-card')).to_have_count(1)
  api.rows=[row(f'entry-{i}',f'Entry {i}') for i in range(1102)]
  await page.reload(wait_until='networkidle');await page.wait_for_function('pages.length === 1102')
  offsets=[q.get('offset') for m,path,q in api.calls if m=='GET' and path.endswith('wiki_entries')]
  assert ['500'] in offsets and ['1000'] in offsets
  api.rows=[];await page.reload(wait_until='networkidle');await page.wait_for_function('archiveState === "ready"')
  assert await page.locator('.article-card').count()==0 and not seeds
  api.fail_read=True;await page.reload(wait_until='networkidle');await expect(page.locator('[data-reload]')).to_be_visible()
  api.fail_read=False;api.rows=[row('rohan-nakamura','Rohan Nakamura')]
  await page.locator('[data-reload]').click();await page.wait_for_function('archiveState === "ready"')
  assert not errors,errors
  await ctx.close()
  # Admin drawer, seed idempotency, save, picker/drop uploads, errors, delete, signout.
  api=API(ADMIN);ctx,page,errors,seeds=await setup(browser,api)
  await page.goto(BASE,wait_until='networkidle');await expect(page.locator('#login')).to_contain_text('Admin')
  await open_manager(page)
  await page.locator('#manager-story').select_option('miku-reborn');await page.locator('#manager-category').select_option('character')
  await expect(page.locator('.manager-entry')).to_have_count(1)
  await page.locator('#manager-story').select_option('all');await expect(page.locator('#manager-category')).to_have_value('all')
  assert not seeds
  await page.locator('#seed').click();await expect(page.locator('#manager-status')).to_contain_text('13 Artikel importiert')
  assert seeds and len(api.rows)==16  # 15 seed records + custom Test Hero; 2 duplicates ignored.
  await page.locator('#seed').click();await expect(page.locator('#manager-status')).to_contain_text('0 Artikel importiert')
  assert next(x for x in api.rows if x['slug']=='rohan-nakamura')['subtitle']=='Subtitle'
  await page.locator('#manager-dialog [data-new]').click()
  for key,val in {'title':'New <script>','slug':'new-entry','subtitle':'New subtitle','universeCode':'2501','summary':'Test Hero & Rohan Nakamura','body':'## History\nTest Hero is here.'}.items():await page.locator(f'#editor [name="{key}"]').fill(val)
  await page.locator('#editor [name="stories"]').first.check()
  await page.locator('#editor-image-upload input').set_input_files({'name':'test.png','mimeType':'image/png','buffer':IMAGE})
  await expect(page.locator('#editor-image-upload .upload-status')).to_contain_text('ausgewählt')
  await page.locator('#editor [type=submit]').click();await expect(page.locator('h1')).to_have_text('New <script>')
  saved=next(x for x in api.rows if x['slug']=='new-entry');assert '/character/new-entry.png?v=' in saved['image_url']
  await expect(page.locator('.portrait img')).to_have_attribute('src',saved['image_url'])
  # A replacement is uploaded on drop, changes only image_url, and uses the category path.
  await page.locator('#entry-upload').evaluate("""(box) => {const dt=new DataTransfer();dt.items.add(new File([new Uint8Array([1,2,3])],'replacement.webp',{type:'image/webp'}));box.dispatchEvent(new DragEvent('drop',{bubbles:true,dataTransfer:dt}));}""")
  await expect(page.locator('.portrait img')).to_have_attribute('src',__import__('re').compile(r'.*/character/new-entry.webp\?v=.*'))
  assert saved['title']=='New <script>'
  api.fail_upload=True
  await page.locator('#entry-upload input').set_input_files({'name':'bad.png','mimeType':'image/png','buffer':IMAGE})
  await expect(page.locator('#entry-upload .upload-status')).to_contain_text('fehlgeschlagen')
  api.fail_upload=False
  await page.locator('#entry-upload input').set_input_files({'name':'bad.svg','mimeType':'image/svg+xml','buffer':b'<svg/>'})
  await expect(page.locator('#entry-upload .upload-status')).to_contain_text('JPEG')
  await page.locator('[data-edit]').click();await page.locator('#editor [name="title"]').fill('Edited title')
  await page.locator('#editor-image-upload input').set_input_files({'name':'editor.png','mimeType':'image/png','buffer':IMAGE})
  await expect(page.locator('#editor-image-upload .upload-status')).to_contain_text('Bild gespeichert')
  await expect(page.locator('#editor [name="title"]')).to_have_value('Edited title')
  await page.locator('#editor [type=submit]').click();await expect(page.locator('h1')).to_have_text('Edited title')
  # Verify image URL write failure remains visible and can be retried.
  api.fail_image_save=True
  await page.locator('#entry-upload input').set_input_files({'name':'error.png','mimeType':'image/png','buffer':IMAGE})
  await expect(page.locator('#entry-upload .upload-status')).to_contain_text('Bildadresse nicht gespeichert')
  api.fail_image_save=False
  await page.set_viewport_size({'width':390,'height':844});assert await page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  await open_manager(page);assert await page.evaluate('document.querySelector("#manager-dialog").scrollWidth <= innerWidth')
  page.on('dialog',lambda dialog:dialog.accept())
  await page.locator('[data-delete="new-entry"]').click();await expect(page.locator('[data-delete="new-entry"]')).to_have_count(0)
  await page.locator('#manager-dialog [data-close]').click()
  await page.locator('#login').click();await page.locator('#logout').click();await expect(page.locator('#login')).to_contain_text('Admin Login')
  await expect(page.locator('[data-edit], #entry-upload, [data-new]:visible')).to_have_count(0)
  assert not errors,errors
  await ctx.close()
  # Earlier admin addresses no longer receive admin controls.
  for email in ['weeegepie420@gmail.com','gradygadroen@gmail.com']:
   api=API(email);ctx,page,errors,seeds=await setup(browser,api)
   await page.goto(BASE+'/#/wiki/rohan-nakamura',wait_until='networkidle')
   await expect(page.locator('#login')).to_contain_text('Konto')
   await expect(page.locator('[data-edit], #entry-upload')).to_have_count(0)
   await page.locator('#login').click();await expect(page.locator('[data-manager]')).to_have_count(0)
   assert not errors
   await ctx.close()
  await browser.close()
  print('PASS: database-only reads + pagination, hash/query links, themes, filters, safe hyperlinks, exact admin UI, non-overwriting seed, CRUD, picker/drop images, preview, upload failures, mobile, signout.')

if __name__=='__main__':asyncio.run(main())
