"""Validate the authored source pack, standalone SQL and admin/image import.
Uses isolated PostgreSQL and mocked Supabase HTTP, never live writes.
"""
import asyncio
from collections import Counter
import hashlib
import json
from pathlib import Path
from playwright.async_api import async_playwright, expect
from test_ui import API, ADMIN, BASE, BROWSER, setup, open_manager
from test_migration import BOOTSTRAP

ROOT=Path(__file__).resolve().parents[1]
PACK=json.loads((ROOT/'content/source-library.json').read_text())
LEGACY=json.loads((ROOT/'content/legacy-seed.json').read_text())

def to_row(e):
 return dict(slug=e['slug'],title=e['title'],aliases=e['aliases'],category=e['category'],stories=e['stories'],universe_code=e['universeCode'],subtitle=e['subtitle'],image_url=e['image'],infobox=e['infobox'],summary=e['summary'],sections=e['sections'])

def validate_pack():
 assert len(PACK['entries'])==102
 assert Counter(e['category'] for e in PACK['entries'])==dict(character=37,location=29,lore=24,term=12)
 assert len({e['slug'] for e in PACK['entries']})==102
 assert {s['file'] for s in PACK['sourceInventory'].values()}=={p.name for p in (ROOT/'sources').iterdir() if p.is_file()}
 for source in PACK['sourceInventory'].values():assert hashlib.sha256((ROOT/'sources'/source['file']).read_bytes()).hexdigest()==source['sha256']
 for entry in PACK['entries']:
  assert entry['sourceRefs'] and entry['sections'][-1]['heading']=='Sources & continuity'
  assert all(r['source'] in PACK['sourceInventory'] for r in entry['sourceRefs'])
  assert all(s['heading'] and s['content'] for s in entry['sections'])
 assert (ROOT/'assets/wiki/lore/possessed-mind.jpg').read_bytes()==(ROOT/'sources/The Curse of Isekai Possessed Mind.jpg').read_bytes()
 by_slug={e['slug']:e for e in PACK['entries']}
 assert by_slug['grace-gureisu']['title']=='Gureisu' and 'Grace' not in by_slug['grace-gureisu']['aliases']
 assert by_slug['grace']['title']=='Grace'
 assert set(['rohan-2514','ayato-2514','rohan-2531','yue-ming','yue-mei'])<=set(by_slug)
 assert PACK['images'][0]['entrySlug']=='possessed-mind'

async def test_sql(browser):
 page=await browser.new_page();await page.goto(BASE+'/tests/')
 await page.evaluate("async()=>{const {PGlite}=await import('https://cdn.jsdelivr.net/npm/@electric-sql/pglite@0.6.3/dist/index.js');window.pg=new PGlite();await pg.waitReady}")
 async def sql(text):return await page.evaluate('(sql)=>pg.exec(sql)',text)
 await sql(BOOTSTRAP)
 await sql((ROOT/'supabase/schema.sql').read_text())
 await page.evaluate("""async rows=>{for(const r of rows)await pg.query('insert into wiki_entries(slug,title,aliases,category,stories,universe_code,subtitle,image_url,infobox,summary,sections) values($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)',Object.values(r))}""",[to_row(e) for e in LEGACY])
 await sql("update wiki_entries set title='My manually edited Birmingham' where slug='birmingham'; update wiki_entries set image_url='https://images.example/my-portrait.jpg' where slug='grace-gureisu'")
 migration=(ROOT/'supabase/import_sources.sql').read_text()
 await sql(migration)
 rows=(await sql('select slug,title,image_url,updated_at,summary from wiki_entries'))[0]['rows'];data={r['slug']:r for r in rows}
 assert len(rows)==106  # 102 pack, 3 untouched legacy-only, 1 legacy fixture.
 assert data['birmingham']['title']=='My manually edited Birmingham'
 assert data['grace-gureisu']['title']=='Gureisu'
 assert data['grace-gureisu']['image_url']=='https://images.example/my-portrait.jpg'
 assert data['rohan-nakamura']['summary']==PACK['entries'][0]['summary']
 assert data['possessed-mind']['image_url'].endswith('/assets/wiki/lore/possessed-mind.jpg')
 await sql(migration)
 after=(await sql('select updated_at from wiki_entries where slug=\'rohan-nakamura\''))[0]['rows'][0]['updated_at']
 assert after==data['rohan-nakamura']['updated_at']
 await sql("update wiki_entries set title='Custom Grace' where slug='grace'")
 await sql(migration)
 assert (await sql("select title from wiki_entries where slug='grace'"))[0]['rows'][0]['title']=='Custom Grace'
 await page.close()

async def test_admin_import(browser):
 api=API(ADMIN,empty=True)
 api.rows=[dict(to_row(e),id=e['slug'],updated_at='2026-12-09T12:00:00Z') for e in LEGACY]
 next(e for e in api.rows if e['slug']=='birmingham')['title']='My manually edited Birmingham'
 next(e for e in api.rows if e['slug']=='grace-gureisu')['image_url']='https://images.example/my-portrait.jpg'
 ctx,page,errors,_=await setup(browser,api)
 await ctx.route('**/storage/v1/object/public/wcu-images/lore/possessed-mind.jpg*',lambda route:route.fulfill(body=(ROOT/'assets/wiki/lore/possessed-mind.jpg').read_bytes(),content_type='image/jpeg'))
 requests=[];page.on('request',lambda r:requests.append(r.url))
 await page.goto(BASE,wait_until='networkidle')
 assert not any('/content/source-library.json' in u for u in requests)
 await open_manager(page)
 await page.locator('#import-sources').click()
 await expect(page.locator('#manager-status')).to_contain_text('90 neue Artikel',timeout=30000)
 await expect(page.locator('#manager-status')).to_contain_text('1 Cover hochgeladen')
 assert len(api.rows)==105
 assert next(e for e in api.rows if e['slug']=='birmingham')['title']=='My manually edited Birmingham'
 assert next(e for e in api.rows if e['slug']=='grace-gureisu')['title']=='Gureisu'
 assert next(e for e in api.rows if e['slug']=='grace-gureisu')['image_url']=='https://images.example/my-portrait.jpg'
 image=next(e for e in api.rows if e['slug']=='possessed-mind')['image_url']
 assert '/storage/v1/object/public/wcu-images/lore/possessed-mind.jpg?v=' in image
 uploads=[c for c in api.calls if c[0]=='POST' and c[1].startswith('/storage/v1/object/')]
 assert len(uploads)==1
 await page.locator('#import-sources').click()
 await expect(page.locator('#manager-status')).to_contain_text('0 neue Artikel')
 await expect(page.locator('#manager-status')).to_contain_text('0 Cover hochgeladen')
 assert len([c for c in api.calls if c[0]=='POST' and c[1].startswith('/storage/v1/object/')])==1
 await page.locator('#manager-story').select_option('possessed-mind')
 assert await page.locator('.manager-entry').count()>5
 await page.locator('#manager-category').select_option('character')
 await expect(page.locator('.manager-entry')).to_have_count(6)
 await page.locator('#manager-dialog [data-close]').click()
 await page.goto(BASE+'/?page=possessed-mind',wait_until='networkidle')
 await expect(page.locator('.portrait.book-cover img')).to_have_attribute('src',image)
 await expect(page.locator('.portrait.book-cover>span')).to_be_hidden()
 await expect(page.locator('.lead a[href="#/wiki/rohan-2514"]')).to_have_count(1)
 await expect(page.locator('.lead a[href="#/wiki/ayato-2514"]')).to_have_count(1)
 await expect(page.locator('.article-body')).to_contain_text('Sources & continuity')
 await page.screenshot(path='/tmp/wcu-source-cover.png',full_page=True)
 await page.set_viewport_size({'width':390,'height':844});assert await page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 assert not errors,errors
 await ctx.close()
 # Interrupted Storage transfer leaves a valid asset URL; rerun repairs the cover.
 api=API(ADMIN,empty=True);api.fail_upload=True
 ctx,page,errors,_=await setup(browser,api);await page.goto(BASE,wait_until='networkidle');await open_manager(page)
 await page.locator('#import-sources').click()
 await expect(page.locator('#manager-status')).to_contain_text('Fehler',timeout=30000)
 assert len(api.rows)==102
 assert next(e for e in api.rows if e['slug']=='possessed-mind')['image_url'].endswith('/assets/wiki/lore/possessed-mind.jpg')
 api.fail_upload=False
 await page.locator('#import-sources').click()
 await expect(page.locator('#manager-status')).to_contain_text('1 Cover hochgeladen',timeout=30000)
 assert len(api.rows)==102
 assert not errors,errors
 await ctx.close()

async def main():
 validate_pack()
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path=BROWSER,args=['--no-sandbox'])
  await test_sql(browser)
  await test_admin_import(browser)
  await browser.close()
 print('PASS: all six source files inventoried, 102 cited entries, intact cover, PostgreSQL upserts/reruns, safe legacy corrections, manual text/image preservation, admin Storage import and retry, story filters, cover layout and mobile.')

if __name__=='__main__':asyncio.run(main())
