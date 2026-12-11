"""Run the SQL migration against in-memory PostgreSQL (PGlite), including RLS.
Requires Playwright, Brave/Chromium, internet for PGlite, and a local HTTP server.
WCU_TEST_URL and WCU_BROWSER override the defaults. No live Supabase writes.
"""
import asyncio
import json
import os
from pathlib import Path
from playwright.async_api import async_playwright

BASE = os.environ.get('WCU_TEST_URL', 'http://localhost:8091')
BROWSER = os.environ.get('WCU_BROWSER', '/opt/brave.com/brave/brave')
ROOT = Path(__file__).resolve().parents[1]

BOOTSTRAP = """
create role service_role bypassrls;
create role anon;
create role authenticated;
create schema auth;
create schema storage;
create function auth.jwt() returns jsonb language sql stable as $$
 select coalesce(nullif(current_setting('request.jwt.claims',true),''),'{}')::jsonb;
$$;
grant usage on schema auth,storage to anon,authenticated;
create table storage.buckets(id text primary key,name text,public boolean,file_size_limit bigint,allowed_mime_types text[]);
create table storage.objects(id uuid primary key default gen_random_uuid(),bucket_id text,name text);
alter table storage.objects enable row level security;
grant select,insert,update,delete on storage.objects to anon,authenticated;
-- Simulate an existing dangerously broad policy: restrictive guards must win.
create policy unrelated_broad_write on storage.objects for all to anon,authenticated using(true) with check(true);
create table public.wiki_pages(slug text primary key,content jsonb,updated_at timestamptz default now());
insert into public.wiki_pages values ('legacy-entry','{"title":"Legacy edited title","aliases":["Old"],"category":"character","stories":["curse-of-isekai"],"universeCode":"2501","subtitle":"Saved legacy article","image":"","infobox":{"Status":"Alive"},"summary":"Edited online","sections":[{"heading":"History","content":"Preserved"}]}',now());
"""

async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path=BROWSER,args=['--no-sandbox'])
  page=await browser.new_page()
  await page.goto(BASE+'/tests/',wait_until='domcontentloaded')
  await page.evaluate("""async () => {
    const {PGlite}=await import('https://cdn.jsdelivr.net/npm/@electric-sql/pglite@0.6.3/dist/index.js');
    window.pg=new PGlite();await pg.waitReady;
  }""")
  async def sql(text):return await page.evaluate('(sql)=>pg.exec(sql)',text)
  await sql(BOOTSTRAP)
  migration=(ROOT/'supabase/schema.sql').read_text()
  await sql(migration)
  await sql(migration)  # Reruns must be safe.
  await sql((ROOT/'supabase/assistant_settings.sql').read_text())
  result=await sql("select title from public.wiki_entries where slug='legacy-entry'")
  assert result[0]['rows'][0]['title']=='Legacy edited title'
  # All original seed entries also satisfy the database constraints.
  entries=await page.evaluate("""async()=>{const {WCU_WIKI_PAGES}=await import('/seed-data.js');return WCU_WIKI_PAGES} """)
  for entry in entries:
   sections=json.dumps(entry['sections']).replace("'","''")
   infobox=json.dumps(entry['infobox']).replace("'","''")
   title=entry['title'].replace("'","''")
   await sql(f"insert into wiki_entries(slug,title,category,sections,infobox) values ('{entry['slug']}','{title}','{entry['category']}','{sections}','{infobox}')")
  async def identity(role,email=None,google=True):
   await sql('reset role')
   claims={'email':email,'app_metadata':{'providers':['google' if google else 'email']}}
   await sql("select set_config('request.jwt.claims','"+json.dumps(claims)+"',false)")
   await sql('set role '+role)
  async def denied(statement):
   try:await sql(statement)
   except Exception as error:
    assert any(t in str(error) for t in ['row-level security','permission denied']),str(error)
   else:raise AssertionError('Expected RLS rejection: '+statement)
  for role,email,google in [('anon',None,False),('authenticated','other@gmail.com',True),('authenticated','weeegepie420@gmail.com',True),('authenticated','gradygadroen@gmail.com',True),('authenticated','weegepie420@gmail.com',False)]:
   await identity(role,email,google)
   assert (await sql('select count(*) from wiki_entries'))[0]['rows'][0]['count']==16
   await denied("insert into wiki_entries(slug,title,category) values('unauthorized','Unauthorized','term')")
   if role!='anon':assert (await sql("update wiki_entries set title='Bad' where slug='legacy-entry' returning slug"))[0]['rows']==[]
   if role=='anon':await denied("update wiki_entries set title='Bad' where slug='legacy-entry'")
   if role=='anon':await denied("delete from wiki_entries where slug='legacy-entry'")
   else:assert (await sql("delete from wiki_entries where slug='legacy-entry' returning slug"))[0]['rows']==[]
   await denied("insert into storage.objects(bucket_id,name) values('wcu-images','character/forbidden.png')")
   assert len((await sql('select * from wiki_assistant_settings'))[0]['rows'])==2
   await denied("insert into storage.objects(bucket_id,name) values('wcu-assistant-sprites','miku/sprite.png')")
   if role=='anon':await denied("update wiki_assistant_settings set sprite_url='https://evil.example/x.png'")
   else:assert (await sql("update wiki_assistant_settings set sprite_url='https://evil.example/x.png' returning character"))[0]['rows']==[]
  await identity('authenticated','weegepie420@gmail.com')
  await sql("update wiki_assistant_settings set sprite_url='https://images.example/miku.png' where character='miku'")
  await sql("insert into storage.objects(bucket_id,name) values('wcu-assistant-sprites','miku/sprite.png')")
  await sql("update storage.objects set name='teto/sprite.webp' where bucket_id='wcu-assistant-sprites'")
  await denied("insert into storage.objects(bucket_id,name) values('wcu-assistant-sprites','rohan/sprite.png')")
  await denied("insert into storage.objects(bucket_id,name) values('wcu-assistant-sprites','miku/evil.svg')")
  await sql("insert into wiki_entries(slug,title,category) values('admin-entry','Admin','term')")
  await sql("update wiki_entries set title='Admin edited' where slug='admin-entry'")
  await sql("insert into storage.objects(bucket_id,name) values('wcu-images','character/admin-entry.png')")
  await sql("update storage.objects set name='lore/admin-entry.webp' where bucket_id='wcu-images'")
  await denied("insert into storage.objects(bucket_id,name) values('wcu-images','wrong/admin-entry.png')")
  await denied("insert into storage.objects(bucket_id,name) values('wcu-images','character/admin-entry.svg')")
  await identity('authenticated','other@gmail.com')
  assert len((await sql("select * from storage.objects where bucket_id='wcu-images'"))[0]['rows'])==1
  assert (await sql("update storage.objects set name='term/hacked.png' where bucket_id='wcu-images' returning name"))[0]['rows']==[]
  assert (await sql("delete from storage.objects where bucket_id='wcu-images' returning name"))[0]['rows']==[]
  assert (await sql("update storage.objects set name='miku/sprite.gif' where bucket_id='wcu-assistant-sprites' returning name"))[0]['rows']==[]
  assert (await sql("delete from storage.objects where bucket_id='wcu-assistant-sprites' returning name"))[0]['rows']==[]
  await identity('anon')
  assert len((await sql("select * from storage.objects where bucket_id='wcu-images'"))[0]['rows'])==1
  await identity('authenticated','weegepie420@gmail.com')
  await sql("delete from storage.objects where bucket_id='wcu-images'")
  await sql("delete from wiki_entries where slug='admin-entry'")
  print('PASS: PostgreSQL migration + rerun, legacy conversion, 15 seed records, public reads, exact Google admin writes/deletes, storage paths, broad-policy guards.')
  await browser.close()

if __name__=='__main__':asyncio.run(main())
