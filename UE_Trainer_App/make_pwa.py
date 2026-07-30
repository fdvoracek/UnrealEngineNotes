#!/usr/bin/env python3
"""
Package the trainer as an installable home-screen app.

Emits a `pwa/` folder ready to publish:
  index.html              the trainer, with manifest + icon + service worker wired in
  manifest.webmanifest    name, colours, display mode
  sw.js                   offline cache
  icon-*.png              home-screen icons

The icon reuses the app's own coverage-strip motif -- filled bars on graphite --
so it reads as a progress meter at 60px rather than as a generic glyph.
"""
import json, pathlib, re
from PIL import Image, ImageDraw

OUT = pathlib.Path('pwa'); OUT.mkdir(exist_ok=True)
INK = (18, 23, 29)
RAMP = [(191, 210, 226), (127, 166, 198), (62, 127, 171), (29, 100, 144), (12, 122, 102)]
# Four chunky bars, not seven thin ones: at a 60px home-screen size a 5px bar
# reads as noise. Heights are clearly different so it reads as a gauge.
FILLS = [0.38, 0.66, 0.48, 0.90]
TRACK = (58, 68, 80)          # light enough to separate from the ground at 60px


def icon(size, pad_frac=0.0):
    S = 1024
    im = Image.new('RGB', (S, S), INK)
    d = ImageDraw.Draw(im)
    inset = int(S * (0.19 + pad_frac))
    area = S - inset * 2
    n = len(FILLS)
    gap = area * 0.085
    bw = (area - gap * (n - 1)) / n
    for i, f in enumerate(FILLS):
        x0 = inset + i * (bw + gap)
        top = inset + area * (1 - f)
        d.rectangle([x0, inset, x0 + bw, inset + area], fill=TRACK)
        d.rectangle([x0, top, x0 + bw, inset + area],
                    fill=RAMP[min(len(RAMP) - 1, 1 + int(f * 3))])
    # a baseline, so the bars sit on something and read as a measurement
    d.rectangle([inset, inset + area, inset + area, inset + area + S * 0.022],
                fill=(214, 222, 230))
    return im.resize((size, size), Image.LANCZOS)


for name, size, pad in [('icon-180.png', 180, 0.0), ('icon-192.png', 192, 0.0),
                        ('icon-512.png', 512, 0.0), ('icon-maskable-512.png', 512, 0.06)]:
    icon(size, pad).save(OUT / name, optimize=True)

manifest = {
    "name": "UE5 C++ Interview Trainer",
    "short_name": "UE5 Trainer",
    "description": "Spaced-repetition practice for Unreal Engine 5 C++ interviews.",
    "start_url": "./index.html",
    "scope": "./",
    "display": "standalone",
    "orientation": "portrait",
    "background_color": "#E9EDF1",
    "theme_color": "#E9EDF1",
    "icons": [
        {"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"},
        {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png",
         "purpose": "maskable"},
    ],
}
(OUT / 'manifest.webmanifest').write_text(json.dumps(manifest, indent=2))

# Stale-while-revalidate: the page opens instantly from cache and works with no
# signal, while a fresh copy is fetched in the background for next launch. That
# avoids both the offline failure and being stuck on an old version forever.
(OUT / 'sw.js').write_text('''const CACHE = 'ue5-trainer-v1';
const ASSETS = ['./', './index.html', './manifest.webmanifest',
  './icon-180.png', './icon-192.png', './icon-512.png', './icon-maskable-512.png'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE)
    .then((c) => c.addAll(ASSETS).catch(() => {}))
    .then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys()
    .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;
  e.respondWith(caches.match(e.request).then((hit) => {
    const fresh = fetch(e.request).then((res) => {
      if (res && res.ok) caches.open(CACHE).then((c) => c.put(e.request, res.clone()));
      return res;
    }).catch(() => hit);
    return hit || fresh;
  }));
});
''')

html = pathlib.Path('UE5_Interview_Trainer.html').read_text()
assert '<link rel="manifest"' not in html
html = html.replace('<meta name="theme-color" content="#E9EDF1">',
'''<meta name="theme-color" content="#E9EDF1">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icon-180.png">
<link rel="icon" type="image/png" sizes="512x512" href="icon-512.png">''')
# Registration is guarded: the single-file copy opened from disk has no service
# worker available and must carry on regardless.
html = html.replace('</body>',
'''<script>
if ('serviceWorker' in navigator && location.protocol.indexOf('http') === 0) {
  window.addEventListener('load', function () {
    navigator.serviceWorker.register('sw.js').catch(function () { /* fine without it */ });
  });
}
</script>
</body>''')
(OUT / 'index.html').write_text(html)

for p in sorted(OUT.iterdir()):
    print(f'  pwa/{p.name:<26} {p.stat().st_size/1024:.1f} KB')
