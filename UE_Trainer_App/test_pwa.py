"""Verify the installable package: manifest, icons, service worker, offline."""
import asyncio, functools, http.server, json, os, socketserver, threading
from playwright.async_api import async_playwright
CHROME='/opt/pw-browsers/chromium-1194/chrome-linux/chrome'
PORT=8211
P=[0]; F=[0]
def ok(n,c,e=''):
    if c: P[0]+=1
    else: F[0]+=1; print('  FAIL:',n,e)

class Quiet(http.server.SimpleHTTPRequestHandler):
    extensions_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map)
    extensions_map['.webmanifest'] = 'application/manifest+json'
    def log_message(self, *a): pass

def serve():
    h=functools.partial(Quiet, directory=os.path.abspath('pwa'))
    socketserver.TCPServer.allow_reuse_address=True
    with socketserver.TCPServer(('127.0.0.1',PORT), h) as sd: sd.serve_forever()

async def main():
    threading.Thread(target=serve, daemon=True).start()
    await asyncio.sleep(0.6)
    base=f'http://127.0.0.1:{PORT}/'
    async with async_playwright() as pw:
        br=await pw.chromium.launch(executable_path=CHROME)
        ctx=await br.new_context(viewport={'width':390,'height':844},
                                 is_mobile=True, has_touch=True)
        pg=await ctx.new_page()
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(base+'index.html'); await pg.wait_for_timeout(600)

        # ---- the app itself still works from the package ------------------
        ok('packaged app starts', await pg.locator('.modes').count() == 1)
        ok('all 460 questions present', await pg.evaluate('BANK.length') == 460)

        # ---- manifest ------------------------------------------------------
        href=await pg.evaluate("document.querySelector('link[rel=manifest]').getAttribute('href')")
        ok('manifest is linked', href == 'manifest.webmanifest', href)
        r=await pg.request.get(base+'manifest.webmanifest')
        ok('manifest is served', r.status == 200, r.status)
        mf=json.loads(await r.text())
        ok('opens without browser chrome', mf['display'] == 'standalone', mf.get('display'))
        ok('has a short name for the home screen', mf['short_name'] == 'UE5 Trainer')
        ok('declares a maskable icon',
           any(i.get('purpose') == 'maskable' for i in mf['icons']))
        ok('start_url is relative so it works in a subfolder',
           mf['start_url'].startswith('./'), mf['start_url'])

        # ---- icons ---------------------------------------------------------
        touch=await pg.evaluate("document.querySelector('link[rel=\"apple-touch-icon\"]').getAttribute('href')")
        ok('apple-touch-icon is linked', touch == 'icon-180.png', touch)
        for name, want in (('icon-180.png',180), ('icon-192.png',192),
                           ('icon-512.png',512), ('icon-maskable-512.png',512)):
            rr=await pg.request.get(base+name)
            ok(f'{name} is served', rr.status == 200, rr.status)
            dims=await pg.evaluate('''(async (u) => {
              const b = await (await fetch(u)).blob();
              const bm = await createImageBitmap(b);
              return [bm.width, bm.height]; })''', base+name)
            ok(f'{name} is {want}x{want}', dims == [want, want], dims)

        # ---- service worker ------------------------------------------------
        state=await pg.evaluate('''(async () => {
          const r = await navigator.serviceWorker.ready;
          return r.active ? r.active.state : 'none'; })()''')
        ok('service worker activates', state == 'activated', state)
        cached=await pg.evaluate('''(async () => {
          const names = await caches.keys();
          if (!names.length) return [];
          const c = await caches.open(names[0]);
          return (await c.keys()).map(r => r.url.split('/').pop()); })()''')
        ok('index is cached for offline use',
           any(u in ('index.html','') for u in cached), cached)
        ok('icons are cached too', any('icon-180' in u for u in cached), cached)

        # ---- offline -------------------------------------------------------
        await ctx.set_offline(True)
        await pg.reload(); await pg.wait_for_timeout(700)
        ok('app opens with no network', await pg.locator('.modes').count() == 1)
        ok('questions available offline', await pg.evaluate('BANK.length') == 460)
        await pg.locator('.mode').first.tap(); await pg.wait_for_timeout(300)
        ok('can answer questions offline', await pg.locator('.opt').count() == 4)
        await pg.locator('.opt').first.tap()
        await pg.locator('#submit').tap(); await pg.wait_for_timeout(250)
        ok('grading works offline', await pg.locator('.verdict').count() == 1)
        await ctx.set_offline(False)

        # ---- standalone launch (how it runs from the home screen) ---------
        ok('no page errors', not errs, errs[:2])
        await ctx.close()

        ctx2=await br.new_context(viewport={'width':390,'height':844})
        pg2=await ctx2.new_page()
        await pg2.goto(base+'index.html'); await pg2.wait_for_timeout(500)
        sim=await pg2.evaluate('''(() => {
          // what the app sees when launched from the home screen
          return { standaloneSupported: 'standalone' in navigator
                     || window.matchMedia('(display-mode: standalone)').media !== 'not all',
                   themeColor: (document.querySelector('meta[name=theme-color]')||{}).content,
                   webAppCapable: (document.querySelector('meta[name="apple-mobile-web-app-capable"]')||{}).content,
                   title: (document.querySelector('meta[name="apple-mobile-web-app-title"]')||{}).content }; })()''')
        ok('declares itself web-app capable for iOS', sim['webAppCapable'] == 'yes', sim)
        ok('home-screen label is set', sim['title'] == 'UE5 Trainer', sim)
        ok('status bar colour matches the app', sim['themeColor'] == '#E9EDF1', sim)
        await br.close()
    print(f'\npwa tests: {P[0]} passed, {F[0]} failed')
asyncio.run(main())
