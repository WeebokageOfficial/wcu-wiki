"""Opening/reopening at the top, including a late AI response during the jump."""
import asyncio
from playwright.async_api import async_playwright,expect
from test_ui import BASE,BROWSER,setup
from test_admin_companions import CompanionAPI

async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path=BROWSER,args=['--no-sandbox'])
  ctx,page,errors,_=await setup(browser,CompanionAPI())
  await page.goto(BASE+'/#/admin',wait_until='networkidle')
  await page.locator('[data-theme-choice="teto"]').click()
  await page.emulate_media(reduced_motion='no-preference')
  for width,height in [(1440,800),(390,844)]:
   await page.set_viewport_size({'width':width,'height':height})
   for attempt in range(2):
    await page.locator('[data-ai-general]').click()
    await expect(page.locator('#ai-title')).to_be_focused()
    await expect(page.locator('.companion-flight')).to_be_visible()
    await expect(page.locator('#ai-dialog')).to_have_js_property('scrollTop',0)
    await expect(page.locator('.companion-flight')).to_have_count(0,timeout=4000)
    await expect(page.locator('#ai-dialog')).to_have_js_property('scrollTop',0)
    assert await page.locator('.companion-stage').evaluate('(el)=>{const a=el.getBoundingClientRect(),b=el.closest("dialog").getBoundingClientRect();return a.top>=b.top&&a.bottom<=b.bottom}')
    # Reopen after deliberately scrolling to the composer and focusing it.
    await page.locator('#ai-instruction').focus()
    await page.locator('#ai-dialog').evaluate('(el)=>el.scrollTo({top:el.scrollHeight,behavior:"instant"})')
    await page.keyboard.press('Escape')
    await expect(page.locator('#ai-dialog')).not_to_be_visible()
  # A response to an earlier request must not pull a newly opened editor down again.
  started=asyncio.Event();release=asyncio.Event()
  async def delayed(route):
   if route.request.post_data_json.get('mode')=='greeting':return await route.fallback()
   started.set();await release.wait()
   await route.fulfill(content_type='application/json',body='{"message":"Which story?","draft":null}')
  await ctx.route('**/functions/v1/wiki-assistant',delayed)
  await page.locator('[data-ai-general]').click()
  await page.locator('#ai-instruction').fill('Help me add a new article.')
  await page.locator('#ai-send').click();await started.wait()
  await page.keyboard.press('Escape')
  await page.locator('[data-ai-general]').click()
  release.set()
  await expect(page.locator('#ai-messages')).to_contain_text('Which story?')
  await expect(page.locator('#ai-title')).to_be_focused()
  await expect(page.locator('#ai-dialog')).to_have_js_property('scrollTop',0)
  await expect(page.locator('.companion-flight')).to_have_count(0,timeout=4000)
  assert not errors,errors
  await ctx.close();await browser.close()
 print('PASS: Editor opens/reopens at top on desktop/mobile, heading focus, visible landing, and late responses preserve opening scroll position.')
if __name__=='__main__':asyncio.run(main())
