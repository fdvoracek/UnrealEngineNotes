"""Reproduce a browser with 'dark mode for websites' switched on, and confirm the
in-app light choice still wins."""
import asyncio, os
from playwright.async_api import async_playwright
CHROME='/opt/pw-browsers/chromium-1194/chrome-linux/chrome'
URL='file://'+os.path.abspath('UE5_Interview_Trainer.html')
FORCE=['--enable-features=WebContentsForceDark','--force-dark-mode']
P=[0]; F=[0]
def ok(n,c,e=''):
    if c: P[0]+=1
    else: F[0]+=1; print('  FAIL:',n,e)

async def probe(pg):
    return await pg.evaluate('''(() => ({
      theme: document.documentElement.getAttribute('data-theme'),
      pref: document.documentElement.getAttribute('data-theme-pref'),
      html: getComputedStyle(document.documentElement).backgroundColor,
      body: getComputedStyle(document.body).backgroundColor,
      card: getComputedStyle(document.querySelector('.card')).backgroundColor,
      text: getComputedStyle(document.querySelector('h1')).color,
      header: getComputedStyle(document.querySelector('header')).backgroundColor,
      scheme: getComputedStyle(document.documentElement).colorScheme
    }))()''')

def is_light(c):
    n=[int(x) for x in c.replace('rgba','rgb').strip('rgb()').split(',')[:3]]
    return sum(n)/3 > 150

async def main():
    async with async_playwright() as pw:
        br=await pw.chromium.launch(executable_path=CHROME, args=FORCE)
        for scheme in ('dark','light'):
            ctx=await br.new_context(viewport={'width':390,'height':844}, color_scheme=scheme)
            pg=await ctx.new_page(); await pg.goto(URL); await pg.wait_for_timeout(400)

            # pick light explicitly, the way the pill does
            await pg.evaluate("applyTheme('light')"); await pg.wait_for_timeout(250)
            t=await probe(pg)
            ok(f'[force-dark browser, {scheme} system] attribute is light', t['theme']=='light', t)
            ok(f'[force-dark browser, {scheme} system] color-scheme declared light',
               t['scheme']=='light', t['scheme'])
            ok(f'[force-dark browser, {scheme} system] page background is light',
               is_light(t['body']), t['body'])
            ok(f'[force-dark browser, {scheme} system] card is light', is_light(t['card']), t['card'])
            ok(f'[force-dark browser, {scheme} system] header is light too',
               is_light(t['header']), t['header'])
            ok(f'[force-dark browser, {scheme} system] heading text is dark',
               not is_light(t['text']), t['text'])

            # and dark stays dark
            await pg.evaluate("applyTheme('dark')"); await pg.wait_for_timeout(250)
            t=await probe(pg)
            ok(f'[force-dark browser, {scheme} system] dark choice stays dark',
               not is_light(t['body']) and t['scheme']=='dark', t)
            await ctx.close()
        await br.close()

        # sanity: without the flag it must behave identically
        br=await pw.chromium.launch(executable_path=CHROME)
        ctx=await br.new_context(viewport={'width':390,'height':844}, color_scheme='dark')
        pg=await ctx.new_page(); await pg.goto(URL); await pg.wait_for_timeout(400)
        await pg.evaluate("applyTheme('light')"); await pg.wait_for_timeout(250)
        t=await probe(pg)
        ok('[normal browser] light choice on a dark phone is light', is_light(t['card']), t['card'])
        ok('[normal browser] header matches the light theme', is_light(t['header']), t['header'])
        await br.close()
    print(f'\nforce-dark tests: {P[0]} passed, {F[0]} failed')
asyncio.run(main())
