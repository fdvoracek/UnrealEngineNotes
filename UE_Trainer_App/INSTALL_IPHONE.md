# Putting the trainer on your iPhone home screen

The `pwa/` folder is the trainer packaged as an installable web app. Once installed
it sits on the home screen with its own icon, opens fullscreen with no browser bar,
and runs with no signal.

## What is in the folder

| File | What it does |
|---|---|
| `index.html` | The trainer. Identical to the standalone file plus three icon/manifest links and a service-worker registration |
| `manifest.webmanifest` | Name, colours, and `display: standalone` so it opens without browser chrome |
| `sw.js` | Caches the app so it works offline |
| `icon-180.png` | The home-screen icon iOS uses |
| `icon-192/512/maskable-512.png` | Android and general-purpose sizes |

## It has to be served over HTTPS first

This is the one hard requirement. **Add to Home Screen from a downloaded file does
not work** — iOS will not install a `file://` page as an app, and service workers are
only allowed on `https://` (or localhost). So the folder needs to be online.

Publish the *contents* of `pwa/` — not the folder itself — to the root of a site.
See `HOSTING.md` for the trade-offs, including the copyright question about making
course-derived material public, and the free private option (Cloudflare Pages +
Access) if you would rather it not be.

With GitHub Pages:

```
cd pwa
git init && git add . && git commit -m "UE5 trainer"
git branch -M main
git remote add origin git@github.com:<you>/<repo>.git
git push -u origin main
```

Then **Settings → Pages → Deploy from a branch → main → / (root)**.

## Installing it

1. Open the site **in Safari**. Not Chrome — on iOS, Safari is the reliable path for
   installing a web app.
2. Tap the **Share** button (the square with the arrow).
3. Scroll and tap **Add to Home Screen**.
4. The name is pre-filled as **UE5 Trainer**. Tap **Add**.

You now have an icon among your other apps. Tapping it opens the trainer fullscreen
— no address bar, no tabs — and it keeps working on the Underground.

## Two things that will surprise you

**Your progress will not come with it.** Browser storage is per origin, and on iOS a
home-screen web app is walled off from Safari itself. The installed app starts empty
even though Safari has your history. Move it across once: open the site in Safari,
**Export progress**, open the installed app, **Import progress**. After that, treat
the installed app as the only copy.

**Updates need a nudge.** The service worker serves the cached copy first and fetches
a fresh one in the background, so a change you publish appears on the *next* launch,
not the current one. Open it twice. If it still looks stale, bump `CACHE` in `sw.js`
to `ue5-trainer-v2` and republish.

## What I could and could not verify

Verified here, in Chromium, on a 390x844 touch viewport: the manifest parses and
declares standalone mode, all four icons are served at their stated dimensions, the
service worker reaches `activated`, the app and icons land in the cache, and with the
network switched **off** the app still opens, serves questions, and grades answers.
The icon was checked at 60px — four bars, 8px each, fill levels 40/65/50/90%, 8.4:1
contrast against the ground.

Not verified, because there is no iOS device or WebKit build in this environment: the
Add to Home Screen flow itself, and how iOS renders the icon and status bar. Those
follow documented Apple behaviour and the required tags are present and tested, but
I have not watched it happen on a phone.

## If you specifically want a real .ipa

A genuine native app means wrapping the file in a `WKWebView` with Xcode, or using
Capacitor. That needs a Mac, and signing: a free Apple ID gives you an app that
**expires after seven days** and must be re-installed from Xcode; a paid Developer
account is £79/$99 a year for one that lasts.

For a single offline HTML page it buys nothing over the home-screen install — same
icon placement, same fullscreen launch, same offline behaviour, no expiry and no
annual fee. I would only go native if you needed something the web cannot do, and
this app does not.
