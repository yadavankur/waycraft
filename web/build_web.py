#!/usr/bin/env python3
"""Build the trip app.

  python3 web/build_web.py                      -> web/dist/ (generic app, no trip data; safe to publish)
  python3 web/build_web.py --embed TRIP.json --out FILE.html
                                                -> one private file with a trip baked in (never commit it)

The generic app gets its trip from (in order): the Android app, an embedded trip, or a file the
user loads once on the device (kept in browser storage).
"""
import argparse, json, os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))

HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Trip</title>
<meta name="theme-color" content="#F4EEE2">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Trip">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="icon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Shippori+Mincho+B1:wght@600;800&display=swap">
</head>
<body>
"""

LOADER = r"""
<script>
/* Loader: find a trip, then start the app. Nothing personal is stored in this file. */
(function () {
  function valid(o) { return o && o.trip && Array.isArray(o.days) && o.days.length; }
  function boot(text) {
    var o = JSON.parse(text);
    if (!valid(o)) throw new Error('Not a trip file');
    window.__TRIP = o;
    var src = document.getElementById('app-src'), sc = document.createElement('script');
    sc.textContent = src.textContent; document.body.appendChild(sc);
  }
  var text = null;
  try { if (window.Native && window.Native.getTrip) text = window.Native.getTrip(); } catch (e) {}
  if (!text) { var em = document.getElementById('trip-embed'); if (em && em.textContent.trim()) text = em.textContent; }
  if (!text) { try { text = localStorage.getItem('trip-data'); } catch (e) {} }
  if (text) { try { boot(text); return; } catch (e) { console.error(e); } }
  importScreen();

  function importScreen() {
    var app = document.getElementById('app');
    app.innerHTML = '<div class="imp"><div class="imp-mark">✈️</div><h1>Trip</h1>'
      + '<p>Load your trip file (<b>.json</b>). It stays on this device only.</p>'
      + '<label class="bigbtn">📂 Choose trip file<input id="imp-file" type="file" accept=".json,application/json" hidden></label>'
      + '<details><summary>Or paste the JSON</summary><textarea id="imp-text" rows="6" placeholder="{ &quot;trip&quot;: … }"></textarea><button class="bigbtn sec" id="imp-go">Load pasted trip</button></details>'
      + '<p class="imp-err" id="imp-err" role="alert"></p></div>';
    function take(t) {
      var err = document.getElementById('imp-err');
      if (window.Native && window.Native.importTrip) { window.Native.importTrip(t); return; }
      try { var o = JSON.parse(t); if (!valid(o)) throw new Error('missing "trip" or "days"'); }
      catch (e) { err.textContent = 'That doesn\'t look like a trip file: ' + e.message; return; }
      try { localStorage.setItem('trip-data', t); location.reload(); }
      catch (e) { err.textContent = 'Couldn\'t save it on this device (' + e.message + '). Opening it for now.'; app.innerHTML = ''; boot(t); }
    }
    if (window.Native && window.Native.pickTrip) {
      document.querySelector('.imp label.bigbtn').addEventListener('click', function (ev) { ev.preventDefault(); window.Native.pickTrip(); });
    }
    document.getElementById('imp-file').addEventListener('change', function (ev) {
      var f = ev.target.files[0]; if (!f) return; var r = new FileReader(); r.onload = function () { take(r.result); }; r.readAsText(f);
    });
    document.getElementById('imp-go').addEventListener('click', function () { take(document.getElementById('imp-text').value); });
  }
})();
if ('serviceWorker' in navigator && /^https?:$/.test(location.protocol) && !window.Native) {
  navigator.serviceWorker.register('sw.js').catch(function () {});
}
</script>
"""

IMPORT_CSS = """
<style>
.imp { max-width: 520px; margin: 0 auto; padding: 48px 20px; text-align: center; }
.imp-mark { font-size: 56px; }
.imp h1 { font-family: var(--mincho, serif); font-size: 40px; margin: 8px 0; }
.imp p { font-size: 18px; color: var(--body, #444); }
.imp .bigbtn { display: flex; align-items: center; justify-content: center; margin: 18px 0; cursor: pointer; }
.imp details { text-align: left; margin-top: 18px; }
.imp textarea { width: 100%; box-sizing: border-box; font: 14px/1.4 ui-monospace, monospace; border-radius: 12px; border: 2px solid var(--line, #ccc); padding: 10px; margin: 10px 0; }
.imp-err { color: #B3261E; font-weight: 700; }
</style>
"""

MANIFEST = {"name": "Trip", "short_name": "Trip", "start_url": ".", "scope": ".", "display": "standalone",
            "background_color": "#F4EEE2", "theme_color": "#1F2A44",
            "icons": [{"src": "icon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any maskable"}]}

SW = """const CACHE = 'trip-v1';
const CORE = ['./', 'index.html', 'manifest.webmanifest', 'icon.svg'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(CORE))); self.skipWaiting(); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k))))); self.clients.claim(); });
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  e.respondWith(fetch(e.request).then(r => { const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); return r; })
    .catch(() => caches.match(e.request, { ignoreSearch: true }).then(r => r || caches.match('index.html'))));
});
"""

ICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><defs><radialGradient id="g" cx="256" cy="256" r="205" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#f6bd44"/><stop offset="1" stop-color="#d87714"/></radialGradient></defs><rect width="512" height="512" rx="96" fill="#1F2A44"/><path d="M256.0,256.0 L203.6,126.2 L256.0,56.0Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L256.0,56.0 L308.4,126.2Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L256.0,56.0 L308.4,126.2Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L310.7,127.1 L397.4,114.6Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L397.4,114.6 L384.9,201.3Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L397.4,114.6 L384.9,201.3Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L385.8,203.6 L456.0,256.0Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L456.0,256.0 L385.8,308.4Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L456.0,256.0 L385.8,308.4Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L384.9,310.7 L397.4,397.4Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L397.4,397.4 L310.7,384.9Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L397.4,397.4 L310.7,384.9Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L308.4,385.8 L256.0,456.0Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L256.0,456.0 L203.6,385.8Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L256.0,456.0 L203.6,385.8Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L201.3,384.9 L114.6,397.4Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L114.6,397.4 L127.1,310.7Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L114.6,397.4 L127.1,310.7Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L126.2,308.4 L56.0,256.0Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L56.0,256.0 L126.2,203.6Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L56.0,256.0 L126.2,203.6Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L127.1,201.3 L114.6,114.6Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L114.6,114.6 L201.3,127.1Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L114.6,114.6 L201.3,127.1Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L255.1,148.0 L313.4,117.4Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L313.4,117.4 L333.0,180.3Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L313.4,117.4 L333.0,180.3Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L331.7,179.0 L394.6,198.6Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L394.6,198.6 L364.0,256.9Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L394.6,198.6 L364.0,256.9Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L364.0,255.1 L394.6,313.4Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L394.6,313.4 L331.7,333.0Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L394.6,313.4 L331.7,333.0Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L333.0,331.7 L313.4,394.6Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L313.4,394.6 L255.1,364.0Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L313.4,394.6 L255.1,364.0Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L256.9,364.0 L198.6,394.6Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L198.6,394.6 L179.0,331.7Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L198.6,394.6 L179.0,331.7Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L180.3,333.0 L117.4,313.4Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L117.4,313.4 L148.0,255.1Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L117.4,313.4 L148.0,255.1Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L148.0,256.9 L117.4,198.6Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L117.4,198.6 L180.3,179.0Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L117.4,198.6 L180.3,179.0Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L179.0,180.3 L198.6,117.4Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L198.6,117.4 L256.9,148.0Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L198.6,117.4 L256.9,148.0Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L229.8,191.1 L256.0,161.0Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L256.0,161.0 L282.2,191.1Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L256.0,161.0 L282.2,191.1Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L283.4,191.6 L323.2,188.8Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L323.2,188.8 L320.4,228.6Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L323.2,188.8 L320.4,228.6Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L320.9,229.8 L351.0,256.0Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L351.0,256.0 L320.9,282.2Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L351.0,256.0 L320.9,282.2Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L320.4,283.4 L323.2,323.2Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L323.2,323.2 L283.4,320.4Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L323.2,323.2 L283.4,320.4Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L282.2,320.9 L256.0,351.0Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L256.0,351.0 L229.8,320.9Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L256.0,351.0 L229.8,320.9Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L228.6,320.4 L188.8,323.2Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L188.8,323.2 L191.6,283.4Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L188.8,323.2 L191.6,283.4Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L191.1,282.2 L161.0,256.0Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L161.0,256.0 L191.1,229.8Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L161.0,256.0 L191.1,229.8Z" fill="#000" opacity=".2"/><path d="M256.0,256.0 L191.6,228.6 L188.8,188.8Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L188.8,188.8 L228.6,191.6Z" fill="url(#g)" stroke="#1F2A44" stroke-width="3" stroke-linejoin="round"/><path d="M256.0,256.0 L188.8,188.8 L228.6,191.6Z" fill="#000" opacity=".2"/><path d="M265.9,232.0 L280.0,246.1 L280.0,265.9 L265.9,280.0 L246.1,280.0 L232.0,265.9 L232.0,246.1 L246.1,232.0Z" fill="#f6bd44" stroke="#1F2A44" stroke-width="3"/></svg>"""


def page(embed_json=None):
    src = open(os.path.join(HERE, 'app.src.html'), encoding='utf-8').read()
    icons = json.load(open(os.path.join(HERE, 'icons.json'), encoding='utf-8'))
    js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    src = src.replace('__ICONS__', js(icons))
    embed = ''
    if embed_json is not None:
        embed = '<script type="application/json" id="trip-embed">' + js(embed_json) + '</script>\n'
    return src + IMPORT_CSS + embed + LOADER


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--embed', help='trip JSON to bake in (private output only)')
    ap.add_argument('--out', help='output HTML file when embedding')
    ap.add_argument('--fragment', action='store_true', help='omit <html>/<head> (for hosts that add their own)')
    a = ap.parse_args()
    if a.embed:
        trip = json.load(open(a.embed, encoding='utf-8'))
        body = page(trip)
        title = (trip.get('ui') or {}).get('appTitle', 'Trip')
        html = ('<title>' + title + '</title>\n' + body) if a.fragment else HEAD.replace('<title>Trip</title>', '<title>' + title + '</title>') + body + '\n</body>\n</html>\n'
        html = html.replace('<link rel="manifest" href="manifest.webmanifest">\n', '').replace('<link rel="icon" href="icon.svg" type="image/svg+xml">\n', '')
        open(a.out, 'w', encoding='utf-8').write(html)
        print('wrote', a.out, '(private: contains trip data)')
        return
    dist = os.path.join(HERE, 'dist')
    os.makedirs(dist, exist_ok=True)
    open(os.path.join(dist, 'index.html'), 'w', encoding='utf-8').write(HEAD + page() + '\n</body>\n</html>\n')
    json.dump(MANIFEST, open(os.path.join(dist, 'manifest.webmanifest'), 'w'), indent=1)
    open(os.path.join(dist, 'sw.js'), 'w').write(SW)
    open(os.path.join(dist, 'icon.svg'), 'w').write(ICON)
    # copy into the Android app's assets so the APK ships the same build
    assets = os.path.join(HERE, '..', 'android', 'app', 'src', 'main', 'assets', 'web')
    if os.path.isdir(os.path.dirname(os.path.dirname(assets))):
        os.makedirs(assets, exist_ok=True)
        shutil.copy(os.path.join(dist, 'index.html'), os.path.join(assets, 'index.html'))
    print('wrote', dist)


if __name__ == '__main__':
    main()
