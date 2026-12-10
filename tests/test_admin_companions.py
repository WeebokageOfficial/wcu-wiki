"""Admin route, persistent sprites, theme companions and general chat. Mocked APIs only."""
import asyncio
import json
from urllib.parse import urlparse
from playwright.async_api import async_playwright,expect
from test_ui import ADMIN,BASE,BROWSER,IMAGE,API,setup
from test_ai_editor import EditingAPI

class CompanionAPI(EditingAPI):
 def __init__(self):
  super().__init__();self.settings=[{'character':'miku','sprite_url':''},{'character':'teto','sprite_url':''}]
 async def handle(self,route):
  if urlparse(route.request.url).path=='/functions/v1/wiki-assistant' and route.request.post_data_json.get('mode')=='greeting':
   name=route.request.post_data_json['character'].title()
   return await route.fulfill(content_type='application/json',body=json.dumps({'greetings':[name+' says: Let us write a new chapter!',name+' says: Your story is waiting!',name+' says: Tell me your newest idea!']}))
  if urlparse(route.request.url).path=='/rest/v1/wiki_assistant_settings':
   if route.request.method=='POST':
    row=route.request.post_data_json
    next(s for s in self.settings if s['character']==row['character']).update(row)
   return await route.fulfill(content_type='application/json',body=json.dumps(self.settings))
  return await super().handle(route)

async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path=BROWSER,args=['--no-sandbox'])
  api=CompanionAPI();ctx,page,errors,_=await setup(browser,api)
  await page.goto(BASE+'/#/admin',wait_until='networkidle')
  await expect(page.locator('h1')).to_have_text('Geschichten wachsen hier.')
  await expect(page.locator('.companion-control:has([data-ai-general]) .companion-idle-bubble')).to_be_visible()
  await expect(page.locator('[data-ai-general] img')).to_have_count(0)
  for theme in ['miku','teto']:
   await page.locator(f'[data-theme-choice="{theme}"]').click()
   await expect(page.locator('[data-ai-general]')).to_contain_text('Bearbeiten mit '+theme.title())
   await expect(page.locator('.companion-control:has([data-ai-general]) .companion-idle-bubble')).to_contain_text(theme.title()+' says:')
   await page.locator('[data-ai-general]').click()
   await expect(page.locator('#ai-title')).to_have_text('Bearbeiten mit '+theme.title())
   await expect(page.locator('.companion-stage')).to_have_attribute('data-character',theme)
   assert await page.locator('.companion-speech').inner_text()
   await page.locator('[data-ai-close]').click()
  # Neutral themes choose randomly rather than inheriting the last vocaloid theme.
  await page.evaluate('window.originalRandom=Math.random;Math.random=()=>.1')
  await page.locator('[data-theme-choice="rohan"]').click()
  await expect(page.locator('[data-ai-general]')).to_contain_text('Bearbeiten mit Miku')
  await page.evaluate('Math.random=()=>.9')
  await page.locator('[data-theme-choice="grace"]').click()
  await expect(page.locator('[data-ai-general]')).to_contain_text('Bearbeiten mit Teto')
  await page.evaluate('Math.random=window.originalRandom')
  await page.locator('[data-theme-choice="teto"]').click()
  await page.emulate_media(reduced_motion='no-preference')
  assert await page.locator('.companion-control:has([data-ai-general]) .companion-idle-sprite').evaluate('(el)=>getComputedStyle(el).animationName')=='idle-sprite-in'
  await page.locator('[data-ai-general]').click()
  await expect(page.locator('.companion-flight')).to_be_visible()
  assert await page.locator('.companion-flight').evaluate('(el)=>el.matches(":popover-open")')
  await expect(page.locator('.companion-control:has([data-ai-general]) .companion-idle-sprite')).to_have_class('companion-idle-sprite companion-away')
  await expect(page.locator('.companion-flight')).to_have_count(0,timeout=4000)
  assert await page.locator('.companion-stage .companion-sprite>span').evaluate('(el)=>getComputedStyle(el).animationName')=='companion-breathe'
  await page.locator('[data-ai-close]').click()
  await expect(page.locator('.companion-away')).to_have_count(0)
  # Closing halfway through the leap must remove its top-layer overlay and restore the page sprite.
  await page.locator('[data-ai-general]').click()
  await expect(page.locator('.companion-flight')).to_be_visible()
  await page.locator('[data-ai-close]').click()
  await expect(page.locator('.companion-flight, .companion-away')).to_have_count(0)
  await page.emulate_media(reduced_motion='reduce')
  await page.locator('[data-sprite-upload="teto"]').set_input_files({'name':'teto.png','mimeType':'image/png','buffer':IMAGE})
  await expect(page.locator('.sprite-card[data-character="teto"] img')).to_be_visible()
  assert '/wcu-assistant-sprites/teto/sprite.png' in api.settings[1]['sprite_url']
  await page.reload(wait_until='networkidle')
  await expect(page.locator('.companion-control:has([data-ai-general]) .companion-idle-sprite img')).to_have_attribute('src',api.settings[1]['sprite_url'])
  await page.locator('[data-ai-general]').click()
  await expect(page.locator('.companion-sprite img')).to_have_attribute('src',api.settings[1]['sprite_url'])
  base=await page.evaluate('WikiStore.fromRow('+json.dumps(api.rows[0])+')')
  draft={**base,'summary':'A newly supplied backstory.'}
  requests=[]
  async def model(route):
   requests.append(route.request.post_data_json)
   await route.fulfill(content_type='application/json',body=json.dumps({'message':'Ha! Rohan has a new chapter.','draft':draft,'baseEntry':base}))
  await ctx.route('**/functions/v1/wiki-assistant',model)
  await page.locator('#ai-instruction').fill('Update Rohan with this new backstory.')
  await page.locator('#ai-send').click()
  await expect(page.locator('#ai-context')).to_have_text(base['title'])
  await expect(page.locator('.companion-speech')).to_contain_text('Rohan has a new chapter')
  assert requests[-1]['general'] and requests[-1]['character']=='teto' and requests[-1]['slug'] is None
  await expect(page.locator('#ai-changes')).to_contain_text('Zusammenfassung')
  await page.locator('#ai-publish').click()
  await expect(page.locator('#ai-status')).to_contain_text('Artikel veröffentlicht')
  assert len(api.rows)==3 and api.rows[0]['summary']==draft['summary']
  await page.locator('[data-ai-close]').click()
  await page.goto(BASE+'/#/admin',wait_until='networkidle')
  await page.set_viewport_size({'width':390,'height':844})
  assert await page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  await page.screenshot(path='/tmp/wcu-admin-mobile.png',full_page=True)
  await page.set_viewport_size({'width':1440,'height':1000})
  await page.screenshot(path='/tmp/wcu-admin-desktop.png',full_page=True)
  await page.locator('[data-ai-general]').click()
  await page.screenshot(path='/tmp/wcu-companion.png',full_page=True)
  await page.evaluate('db.auth.signOut()')
  await expect(page.locator('[data-ai-general], [data-sprite-upload]')).to_have_count(0)
  await expect(page.locator('#ai-dialog')).not_to_be_visible()
  assert not errors,errors
  await ctx.close()
  ctx,page,errors,_=await setup(browser,API())
  await page.goto(BASE+'/#/admin',wait_until='networkidle')
  await expect(page.locator('[data-admin-login]')).to_be_visible()
  await expect(page.locator('[data-ai-general], [data-sprite-upload]')).to_have_count(0)
  assert not errors,errors
  await ctx.close();await browser.close()
 print('PASS: Admin route, theme characters, speech, persistent sprite upload, general existing-article draft and publication, mobile, signout, public gate.')
if __name__=='__main__':asyncio.run(main())
