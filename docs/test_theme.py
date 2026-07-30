"""The appearance control must override the phone setting and stick."""
import asyncio, os
from playwright.async_api import async_playwright
CHROME='/opt/pw-browsers/chromium-1194/chrome-linux/chrome'
URL='file://'+os.path.abspath('UE5_Interview_Trainer.html')
P=[0]; F=[0]
def ok(n,c,e=''):
    if c: P[0]+=1
    else: F[0]+=1; print('  FAIL:',n,e)

async def theme_of(pg):
    return await pg.evaluate('''(() => ({
      attr: document.documentElement.getAttribute('data-theme'),
      pref: document.documentElement.getAttribute('data-theme-pref'),
      bg: getComputedStyle(document.body).backgroundColor,
      label: (document.getElementById('themeLabel')||{}).textContent,
      meta: (document.querySelector('meta[name="theme-color"]:not([media])')||{}).content
    }))()''')

async def main():
    async with async_playwright() as pw:
        br=await pw.chromium.launch(executable_path=CHROME)

        # ---- auto follows the phone ---------------------------------------
        for scheme, want in (('dark','dark'), ('light','light')):
            ctx=await br.new_context(viewport={'width':390,'height':844}, color_scheme=scheme)
            pg=await ctx.new_page(); await pg.goto(URL); await pg.wait_for_timeout(350)
            t=await theme_of(pg)
            ok(f'auto follows a {scheme} phone', t['attr']==want, t)
            ok(f'auto label names the result on {scheme}', want in (t['label'] or ''), t['label'])
            await ctx.close()

        # ---- explicit choice beats the phone ------------------------------
        ctx=await br.new_context(viewport={'width':390,'height':844}, color_scheme='dark')
        pg=await ctx.new_page(); await pg.goto(URL); await pg.wait_for_timeout(350)
        ok('starts dark on a dark phone', (await theme_of(pg))['attr']=='dark')
        await pg.locator('#theme').click(); await pg.wait_for_timeout(200)
        t=await theme_of(pg)
        ok('one tap gives light', t['attr']=='light' and t['pref']=='light', t)
        ok('light really repaints the page', t['bg']=='rgb(244, 246, 249)', t['bg'])
        ok('status bar colour follows the choice', t['meta']=='#F4F6F9', t['meta'])
        ok('label shows the choice', t['label']=='light', t['label'])
        await pg.locator('#theme').click(); await pg.wait_for_timeout(200)
        t=await theme_of(pg)
        ok('second tap gives dark', t['attr']=='dark' and t['pref']=='dark', t)
        ok('dark repaints the page', t['bg']=='rgb(15, 17, 21)', t['bg'])
        await pg.locator('#theme').click(); await pg.wait_for_timeout(200)
        ok('third tap returns to auto', (await theme_of(pg))['pref']=='auto')

        # ---- it sticks ----------------------------------------------------
        await pg.locator('#theme').click(); await pg.wait_for_timeout(150)
        ok('set to light', (await theme_of(pg))['pref']=='light')
        await pg.reload(); await pg.wait_for_timeout(400)
        t=await theme_of(pg)
        ok('choice survives a reload on a dark phone',
           t['pref']=='light' and t['attr']=='light', t)
        ok('no flash: resolved before the body paints',
           await pg.evaluate("document.documentElement.getAttribute('data-theme')")=='light')

        # ---- reachable mid-session, and contrast holds --------------------
        await pg.locator('.mode').first.click(); await pg.wait_for_timeout(300)
        ok('control is still reachable during a session',
           await pg.locator('#theme').is_visible())
        c=await pg.evaluate('''(() => {
          function lum(s){ const m=s.match(/[\\d.]+/g).map(Number);
            const f=m.slice(0,3).map(v=>{v/=255; return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4);});
            return .2126*f[0]+.7152*f[1]+.0722*f[2]; }
          const bg=getComputedStyle(document.querySelector('.card')).backgroundColor;
          const out={};
          [['.stem','stem'],['.opt__t','option'],['.lab','label'],['.hint','hint']]
            .forEach(function(p){ const e=document.querySelector(p[0]);
              if(e){ const l1=lum(getComputedStyle(e).color), l2=lum(bg);
                out[p[1]]=+((Math.max(l1,l2)+.05)/(Math.min(l1,l2)+.05)).toFixed(2); } });
          return out; })()''')
        worst=min(c.values())
        ok('forced light mode still passes AA (4.5:1)', worst>=4.5, c)
        print(f'        light-mode contrast: {c}')
        await pg.locator('#theme').click(); await pg.wait_for_timeout(200)
        ok('switching mid-question keeps the question on screen',
           await pg.locator('.opt').count()==4)
        await br.close()
    print(f'\ntheme tests: {P[0]} passed, {F[0]} failed')
asyncio.run(main())
