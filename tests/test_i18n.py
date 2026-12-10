"""Three interface languages, safe article content, persistent preferences and localized AI requests."""
import asyncio,json
from urllib.parse import urlparse
from playwright.async_api import async_playwright,expect
from test_ui import API,BASE,BROWSER,setup
from test_admin_companions import CompanionAPI

class LanguagesAPI(CompanionAPI):
 def __init__(self):super().__init__();self.greetings=[];self.messages=[]
 async def handle(self,route):
  if urlparse(route.request.url).path=='/functions/v1/wiki-assistant':
   body=route.request.post_data_json;language=body.get('language')
   if body.get('mode')=='greeting':
    self.greetings.append(body)
    line={'en':'Let’s write your next chapter!','de':'Schreiben wir dein nächstes Kapitel!','id':'Ayo tulis bab berikutnya!'}[language]
    result={'greetings':[line,line,line]}
   else:
    self.messages.append(body);result={'message':{'en':'Which story?','de':'Welche Geschichte?','id':'Kisah yang mana?'}[language],'draft':None}
   return await route.fulfill(content_type='application/json',body=json.dumps(result))
  return await super().handle(route)

async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path=BROWSER,args=['--no-sandbox'])
  api=API();api.rows[0]['title']='Zusammenfassung';api.rows[0]['summary']='Viele Welten. Ein Universum.'
  ctx,page,errors,_=await setup(browser,api,language=None)
  await page.goto(BASE,wait_until='networkidle')
  await expect(page.locator('html')).to_have_attribute('lang','en')
  await expect(page.locator('h1')).to_have_text('Many worlds.One universe.')
  assert await page.locator('[data-language-select] option').count()==3
  await page.locator('[data-language-select]').select_option('id')
  await expect(page.locator('h1')).to_have_text('Banyak dunia.Satu semesta.')
  await expect(page.locator('#navigation')).to_contain_text('Semua artikel')
  await page.reload(wait_until='networkidle')
  await expect(page.locator('html')).to_have_attribute('lang','id')
  await expect(page.locator('[data-language-select]')).to_have_value('id')
  await page.goto(BASE+'/?page=rohan-nakamura',wait_until='networkidle')
  await expect(page.locator('h1')).to_have_text('Zusammenfassung')
  await expect(page.locator('.article-body .lead')).to_have_text(api.rows[0]['summary'])
  link=page.url
  for language,label in [('de','← Zurück zum Archiv'),('en','← Back to the archive'),('id','← Kembali ke arsip')]:
   await page.locator('[data-language-select]').select_option(language)
   await expect(page.locator('html')).to_have_attribute('lang',language)
   await expect(page.locator('#content>.section-head .text-button')).to_have_text(label)
   assert page.url==link
   await expect(page.locator('h1')).to_have_text('Zusammenfassung')
  for width in [320,390,850,1024]:
   await page.set_viewport_size({'width':width,'height':844})
   assert await page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  assert not errors,errors
  await ctx.close()

  api=LanguagesAPI();ctx,page,errors,_=await setup(browser,api,language=None)
  await page.goto(BASE+'/#/admin',wait_until='networkidle')
  await page.locator('[data-theme-choice="miku"]').click()
  await expect(page.locator('h1')).to_have_text('Stories grow here.')
  await expect(page.locator('[data-ai-general]')).to_contain_text('Edit with Miku')
  await expect(page.locator('.companion-control:has([data-ai-general]) [data-greeting]')).to_have_text('Let’s write your next chapter!')
  await page.locator('[data-ai-general]').click()
  await expect(page.locator('#ai-send')).to_have_text('Send ↗')
  instruction='Artikel: Keep my exact words, not translated.'
  await page.locator('#ai-instruction').fill(instruction)
  await page.locator('#ai-files').set_input_files({'name':'remove-Artikel.txt','mimeType':'text/plain','buffer':b'Preserve these source notes.'})
  await page.locator('[data-ai-close]').click()
  for language,title,send,greeting in [('de','Bearbeiten mit Miku','Senden ↗','Schreiben wir dein nächstes Kapitel!'),('id','Edit dengan Miku','Kirim ↗','Ayo tulis bab berikutnya!'),('en','Edit with Miku','Send ↗','Let’s write your next chapter!')]:
   await page.locator('[data-language-select]').select_option(language)
   await expect(page.locator('[data-ai-general]')).to_contain_text(title)
   await expect(page.locator('.companion-control:has([data-ai-general]) [data-greeting]')).to_have_text(greeting)
   await page.locator('[data-ai-general]').click()
   await expect(page.locator('#ai-send')).to_have_text(send)
   await expect(page.locator('#ai-instruction')).to_have_value(instruction)
   await expect(page.locator('#ai-attachments')).to_contain_text('remove-Artikel.txt')
   await page.locator('[data-ai-close]').click()
  assert len([r for r in api.greetings if r['character']=='miku' and r['language']=='en'])==1
  await page.locator('[data-language-select]').select_option('id')
  await page.locator('[data-ai-general]').click()
  await page.locator('[data-ai-remove-file]').click()
  await expect(page.locator('#ai-attachments')).to_be_empty()
  await expect(page.locator('label[for="ai-instruction"]')).to_have_text('Apa yang ingin kamu ubah?')
  await page.locator('#ai-send').click()
  await expect(page.locator('#ai-messages')).to_contain_text('Kisah yang mana?')
  assert api.messages[-1]['language']=='id' and api.messages[-1]['instruction']==instruction
  await expect(page.locator('#ai-messages .user p')).to_have_text(instruction)
  await page.locator('[data-ai-close]').click()
  await page.locator('#content [data-new]').click()
  await expect(page.locator('#editor-title')).to_have_text('Artikel wiki baru')
  await expect(page.locator('#editor [name="title"]')).to_have_value('')
  await expect(page.locator('#editor label').filter(has=page.locator('input[name="title"]'))).to_contain_text('Judul')
  await page.locator('#editor-dialog [data-close]').click()
  await page.set_viewport_size({'width':320,'height':844})
  assert await page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  assert await page.locator('.admin-assistant-panel').evaluate('(el)=>el.scrollWidth <= el.clientWidth')
  await page.screenshot(path='/tmp/wcu-language-id-mobile.png',full_page=True)
  assert not errors,errors
  await ctx.close()

  ctx,page,errors,_=await setup(browser,API(),language='unsupported')
  await page.goto(BASE,wait_until='networkidle')
  await expect(page.locator('html')).to_have_attribute('lang','en')
  assert not errors,errors
  await ctx.close();await browser.close()
 print('PASS: English default, German/Indonesian switch and persistence, safe unchanged article text, stable routes, localized AI and greetings, preserved drafts/files, attachment removal, manual forms and mobile.')
if __name__=='__main__':asyncio.run(main())
