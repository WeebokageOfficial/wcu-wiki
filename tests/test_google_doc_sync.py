"""Run actual Apps Script in Chromium with service doubles; test upsert columns in PostgreSQL.
No live Google account, private key or Supabase write is used.
"""
import asyncio,json
from pathlib import Path
from playwright.async_api import async_playwright
from test_ui import BASE,BROWSER
from test_migration import BOOTSTRAP
ROOT=Path(__file__).resolve().parents[1]

async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path=BROWSER,args=['--no-sandbox'])
  page=await browser.new_page();await page.goto(BASE+'/tests/',wait_until='domcontentloaded')
  imported=json.loads((ROOT/'supabase/import_sources.sql').read_text().split('$wcu_entries$')[1])
  expected=[{k:v for k,v in next(row for row in imported if row['slug']==slug).items() if k!='image_url'} for slug in ['rohan-nakamura','birmingham']]
  result=await page.evaluate(r'''({source,template,expected})=>{
   const assert=(test,label)=>{if(!test)throw new Error(label)};
   const props=new Map(),fetches=[],alerts=[],logs=[],menu=[],opens=[];
   let activeTabId='master-tab',active=true,lockBusy=false,locked=false,networkError=false,status=204;
   const types={PARAGRAPH:'paragraph',LIST_ITEM:'list',TABLE:'table'};
   const headings={TITLE:'title',SUBTITLE:'subtitle',NORMAL:'normal'};for(let i=1;i<=6;i++)headings['HEADING'+i]='h'+i;
   function body(text,native=false){
    const elements=text.split('\n').map(line=>{
     const match=line.match(/^(#{1,6}) (.*)$/);const value=native&&match?match[2]:line;
     const heading=native&&match?headings['HEADING'+match[1].length]:headings.NORMAL;
     const paragraph={getText:()=>value,getHeading:()=>heading};
     return {getType:()=>types.PARAGRAPH,asParagraph:()=>paragraph,asListItem:()=>paragraph};
    });
    return {getNumChildren:()=>elements.length,getChild:i=>elements[i]};
   }
   const savedBody=body(template);let activeBody=savedBody;
   const doc={getId:()=> 'master-doc',getBody:()=>activeBody,getActiveTab:()=>({getId:()=>activeTabId}),
    getTab:id=>id==='master-tab'?{asDocumentTab:()=>({getBody:()=>savedBody})}:null};
   const ui={ButtonSet:{OK:'OK'},alert:(...args)=>alerts.push(args),createMenu:name=>{
    assert(name==='WCU Wiki','menu name');const builder={addItem:(label,handler)=>{menu.push({label,handler});return builder},addSeparator:()=>builder,addToUi:()=>{}};return builder;
   }};
   const DocumentApp={ElementType:types,ParagraphHeading:headings,getUi:()=>ui,getActiveDocument:()=>active?doc:null,openById:id=>{opens.push(id);return doc}};
   const PropertiesService={getScriptProperties:()=>({getProperty:key=>props.get(key)||null,setProperties:values=>{Object.entries(values).forEach(([key,value])=>props.set(key,value))}})};
   const Utilities={newBlob:value=>({getDataAsString:()=>typeof value==='string'?value:new TextDecoder().decode(value),getBytes:()=>new TextEncoder().encode(value)}),base64DecodeWebSafe:value=>Uint8Array.from(atob(value.replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0))};
   const UrlFetchApp={fetch:(url,options)=>{fetches.push({url,options});if(networkError)throw new Error('network');return {getResponseCode:()=>status,getContentText:()=>JSON.stringify({code:'PGRST_TEST',message:props.get('SUPABASE_SERVICE_ROLE_KEY')})}}};
   let triggers=[{getHandlerFunction:()=> 'unrelatedJob'}];const intervals=[];
   const ScriptApp={getProjectTriggers:()=>triggers.slice(),deleteTrigger:trigger=>{triggers=triggers.filter(t=>t!==trigger)},newTrigger:handler=>{
    const builder={timeBased:()=>builder,everyMinutes:value=>{intervals.push(value);return builder},create:()=>{triggers.push({getHandlerFunction:()=>handler});return triggers.at(-1)}};return builder;
   }};
   const LockService={getScriptLock:()=>({tryLock:()=>{if(lockBusy||locked)return false;locked=true;return true},releaseLock:()=>{locked=false}})};
   const code=new Function('DocumentApp','PropertiesService','Utilities','UrlFetchApp','ScriptApp','LockService','console',source+'\nreturn {onOpen,syncNow,syncOnSchedule,previewSync,installSyncTrigger,removeSyncTrigger,parseBody_,postEntries_,getConfig_,columns:WCU_SYNC.columns};')(DocumentApp,PropertiesService,Utilities,UrlFetchApp,ScriptApp,LockService,{log:message=>logs.push(message)});
   const rejects=(operation,pattern)=>{try{operation()}catch(error){assert(pattern.test(error.message),'Unexpected error: '+error.message);return error}throw new Error('Expected failure')};
   code.onOpen();assert(menu.some(item=>item.label==='Sync Now'&&item.handler==='syncNow'),'manual menu');
   const markdown=code.parseBody_(savedBody),native=code.parseBody_(body(template,true));
   const normalize=rows=>rows.map(row=>({...row,summary:row.summary.replace(/\s+/g,' '),sections:row.sections.map(section=>({...section,content:section.content.replace(/\s+/g,' ')}))}));
   assert(JSON.stringify(normalize(markdown))===JSON.stringify(normalize(expected)),'matches source-library rows and schema');
   assert(JSON.stringify(native)===JSON.stringify(markdown),'native Heading 1/2 equals Markdown');
   assert(code.previewSync()===2&&fetches.length===0,'preview does not send anything');
   props.set('SUPABASE_SERVICE_ROLE_KEY','sb_secret_'+'x'.repeat(40));
   assert(code.syncNow()===2,'manual sync');assert(fetches.length===1,'one atomic bulk request');
   const request=fetches.at(-1),payload=JSON.parse(request.options.payload),url=new URL(request.url);
   assert(url.origin==='https://rdngnlxqphidchfhhgrb.supabase.co'&&url.pathname==='/rest/v1/wiki_entries','project REST endpoint');
   assert(url.searchParams.get('on_conflict')==='slug','unique slug conflict target');
   assert(url.searchParams.get('columns')===code.columns.join(','),'explicit columns');
   assert(request.options.method==='post'&&request.options.headers.Prefer.includes('resolution=merge-duplicates'),'REST upsert');
   assert(request.options.followRedirects===false&&request.options.muteHttpExceptions===true,'controlled HTTP errors');
   assert(!('Authorization' in request.options.headers),'non-JWT secret is not a bearer JWT');
   assert(payload.every(row=>!('image_url' in row)&&!('id' in row)&&!('updated_at' in row)),'never submit server/image columns');
   code.postEntries_([{...payload[0],image_url:'https://evil.example/reset.png',updated_at:'bad',id:'bad'}],code.getConfig_());
   assert(!('image_url' in JSON.parse(fetches.at(-1).options.payload)[0]),'outbound allowlist strips accidental image fields');
   const jwt='eyJhbGciOiJIUzI1NiJ9.'+btoa(JSON.stringify({role:'service_role'})).replace(/=/g,'')+'.signature';props.set('SUPABASE_SERVICE_ROLE_KEY',jwt);
   code.syncNow();assert(fetches.at(-1).options.headers.Authorization==='Bearer '+jwt,'legacy service-role bearer');
   props.set('SUPABASE_SERVICE_ROLE_KEY','eyJhbGciOiJIUzI1NiJ9.'+btoa(JSON.stringify({role:'anon'})).replace(/=/g,'')+'.signature');
   rejects(()=>code.getConfig_(),/server-side service_role/);
   props.set('SUPABASE_SERVICE_ROLE_KEY','sb_publishable_public');rejects(()=>code.getConfig_(),/server-side service_role/);
   props.set('SUPABASE_SERVICE_ROLE_KEY',jwt);
   code.installSyncTrigger();code.installSyncTrigger();
   assert(intervals.every(value=>value===15)&&triggers.filter(t=>t.getHandlerFunction()==='syncOnSchedule').length===1,'idempotent 15-minute trigger');
   assert(triggers.some(t=>t.getHandlerFunction()==='unrelatedJob'),'unrelated triggers preserved');
   assert(props.get('WCU_DOCUMENT_ID')==='master-doc'&&props.get('WCU_TAB_ID')==='master-tab','Doc/tab binding');
   activeTabId='wrong-tab';rejects(()=>code.syncNow(),/Select the master document tab/);
   active=false;activeBody=body('Not a master document');const countBefore=fetches.length;
   code.syncOnSchedule();assert(fetches.length===countBefore+1&&opens.at(-1)==='master-doc','background uses saved Doc/tab, not active context');
   active=true;activeTabId='master-tab';activeBody=savedBody;
   const invalid=[
    [template.replace('WCU_SYNC_END',''),/WCU_SYNC_BEGIN and WCU_SYNC_END/],
    [template.replace('category: character','category: monster'),/category must/],
    [template.replace('"curse-of-isekai"','"all"'),/unknown story ID/],
    [template.replace('aliases: [','aliases: [not-json,'),/one-line JSON array/],
    [template.replace('## Summary','## Infobox'),/Duplicate block/],
    [template.replace('slug: birmingham','slug: rohan-nakamura'),/Duplicate slug/],
    [template.replace('## Metadata','### Metadata'),/Only Heading 1 and Heading 2/],
    [template.replace('category: character','category: character\nimage_url: https://evil.example/x.png'),/Unknown metadata key/],
    [template.replace('## Summary','__proto__: poisoned\n\n## Summary'),/Duplicate or invalid property/],
    ['WCU_SYNC_BEGIN\nWCU_SYNC_END',/No complete articles/]
   ];
   for(const [text,pattern]of invalid){activeBody=body(text);const before=fetches.length;rejects(()=>code.syncNow(),pattern);assert(fetches.length===before&&!locked,'invalid Doc sends nothing and releases lock')}
   activeBody=savedBody;lockBusy=true;const beforeBusy=fetches.length;rejects(()=>code.syncNow(),/Another sync/);assert(fetches.length===beforeBusy,'overlap lock');lockBusy=false;
   status=403;const error=rejects(()=>code.syncNow(),/HTTP 403/);assert(!error.message.includes(jwt),'no key leaked via raw provider error');status=204;
   networkError=true;rejects(()=>code.syncNow(),/network request failed/);networkError=false;
   assert(!JSON.stringify(logs).includes(jwt)&&!JSON.stringify(alerts).includes(jwt)&&!props.get('WCU_LAST_SYNC_ERROR').includes(jwt),'no secrets in results or logs');
   code.removeSyncTrigger();assert(triggers.length===1&&triggers[0].getHandlerFunction()==='unrelatedJob','disable only own sync trigger');
   return {payload,columns:code.columns};
  }''',{'source':(ROOT/'google-apps-script/Code.gs').read_text(),'template':(ROOT/'google-apps-script/DOCUMENT_TEMPLATE.md').read_text(),'expected':expected})
  await page.evaluate('''async()=>{const {PGlite}=await import('https://cdn.jsdelivr.net/npm/@electric-sql/pglite@0.6.3/dist/index.js');window.pg=new PGlite();await pg.waitReady}''')
  await page.evaluate('(sql)=>pg.exec(sql)',BOOTSTRAP+'\n'+(ROOT/'supabase/schema.sql').read_text())
  old=await page.evaluate("""async()=>{const result=await pg.query("insert into wiki_entries(slug,title,category,image_url) values ('rohan-nakamura','Old title','character','https://storage.example/uploaded-rohan.png') returning id,updated_at");return result.rows[0]}""")
  columns=result['columns'];quoted=','.join('"'+column+'"' for column in columns)
  updates=','.join('"'+column+'"=excluded."'+column+'"' for column in columns if column!='slug')
  sql=f'insert into wiki_entries({quoted}) select {quoted} from jsonb_populate_recordset(null::wiki_entries,$1::jsonb) on conflict(slug) do update set {updates}'
  for attempt in range(2):
   await page.evaluate('({sql,payload})=>pg.query(sql,[JSON.stringify(payload)])',{'sql':sql,'payload':result['payload']})
   rows=await page.evaluate("async()=> (await pg.query(\"select slug,id,title,image_url from wiki_entries where slug in ('rohan-nakamura','birmingham') order by slug\")).rows")
   assert len(rows)==2 and rows[0]['image_url']==''
   assert rows[1]['id']==old['id'] and rows[1]['title']=='Rohan Nakamura'
   assert rows[1]['image_url']==('https://storage.example/uploaded-rohan.png' if attempt==0 else 'https://storage.example/new-admin-upload.png')
   await page.evaluate("()=>pg.exec(\"update wiki_entries set image_url='https://storage.example/new-admin-upload.png' where slug='rohan-nakamura'\")")
  print('PASS: Markdown/native headings, exact import schema, validation before POST, image-column omission, service keys, menus, idempotent trigger, saved tab, locks/errors, and PostgreSQL repeated-upsert image/ID preservation.')
  await browser.close()
if __name__=='__main__':asyncio.run(main())
