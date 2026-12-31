#!/usr/bin/env python3
"""Build the trip app.

  python3 web/build_web.py                      -> web/dist/ (generic app, no trip data; safe to publish)
  python3 web/build_web.py --embed TRIP.json --out FILE.html [--beta]
                                                -> one private file with a trip baked in (never commit it)

The generic app gets its trip from (in order): the Android app, an embedded trip, or a file the
user loads once on the device (kept in browser storage).
"""
import argparse, base64, json, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'brand'))
import make_brand as brand  # noqa: E402


def logo_uri():
    return 'data:image/jpeg;base64,' + base64.b64encode(open(os.path.join(HERE, 'icon-240.jpg'), 'rb').read()).decode()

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
<link rel="icon" href="icon.png" type="image/png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Shippori+Mincho+B1:wght@600;800&display=swap">
</head>
<body>
"""

LOADER = r"""
<script>
/* Waycraft file rules, shared by the launch screen and the app: format version, checks, partial updates. */
window.WC = (function () {
  var FORMAT = 1;
  function arr(v) { return Object.prototype.toString.call(v) === '[object Array]'; }
  function isPatch(o) { return !!o && o.waycraft === 'patch'; }
  function version(o) {
    var f = o && o.format;
    if (f != null && (typeof f !== 'number' || f > FORMAT)) return ['this file is format ' + JSON.stringify(f) + ', but this app reads format ' + FORMAT + '. Update the app, or ask the AI to write format ' + FORMAT + '.'];
    return [];
  }
  /* Lists what is wrong with a trip, as "where: what" lines. Empty list = usable. */
  function checkTrip(o) {
    var V = version(o); if (V.length) return V;
    var E = [], ids = {}, D = /^\d{4}-\d{2}-\d{2}$/, T = /^\d{1,2}:\d{2}$/;
    var TYPES = ['sight', 'walk', 'food', 'shop', 'hotel', 'checkout', 'rest', 'train', 'bus', 'taxi', 'flight', 'layover'], SLOTS = ['morning', 'noon', 'evening'];
    if (!o || typeof o !== 'object' || arr(o)) return ['the file is not a JSON object'];
    if (!o.trip || typeof o.trip !== 'object') E.push('missing "trip"');
    else { if (!D.test(o.trip.start || '')) E.push('trip.start: should be a date like 2027-04-02'); if (!D.test(o.trip.end || '')) E.push('trip.end: should be a date like 2027-04-06'); }
    if (!arr(o.days) || !o.days.length) { E.push('missing "days" (a list with at least one day)'); return E; }
    var ref = function (k, list) { var m = {}; (arr(o[list]) ? o[list] : []).forEach(function (x) { if (x && x.id) m[x.id] = 1; }); return m; };
    var bk = ref('id', 'bookings'), st = ref('id', 'stays'), pl = o.places || {};
    ['flights', 'stays', 'bookings', 'packing', 'contacts'].forEach(function (k) { if (o[k] != null && !arr(o[k])) E.push('"' + k + '" should be a list'); });
    function stop(s, w) {
      if (!s || typeof s !== 'object') { E.push(w + ': not an object'); return; }
      if (!s.id) E.push(w + ': missing "id"'); else if (ids[s.id]) E.push(w + ': id "' + s.id + '" is used twice'); else ids[s.id] = 1;
      if (!T.test(s.time || '')) E.push(w + ': "time" should be HH:MM, got ' + JSON.stringify(s.time));
      if (!s.title) E.push(w + ': missing "title"');
      if (TYPES.indexOf(s.type) < 0) E.push(w + ': "type" should be one of ' + TYPES.join(', ') + ', got ' + JSON.stringify(s.type));
      if (SLOTS.indexOf(s.slot) < 0) E.push(w + ': "slot" should be morning, noon or evening, got ' + JSON.stringify(s.slot));
      if (s.travel && typeof s.travel.minutes !== 'number') E.push(w + ': travel.minutes should be a number');
      if (s.hours != null) ['open', 'close', 'last'].forEach(function (k) { if (s.hours[k] != null && !T.test(s.hours[k])) E.push(w + ': hours.' + k + ' should be HH:MM, got ' + JSON.stringify(s.hours[k])); });
      if (s.until != null && !T.test(s.until)) E.push(w + ': "until" should be HH:MM, got ' + JSON.stringify(s.until));
      if (s.extras != null) { if (!arr(s.extras)) E.push(w + ': "extras" should be a list'); else s.extras.forEach(function (x) { if (!x || !x.title || typeof x.mins !== 'number') E.push(w + ': each "extras" item needs a "title" and "mins" (a number)'); }); }
      if (s.by != null && !T.test(s.by)) E.push(w + ': "by" should be HH:MM, got ' + JSON.stringify(s.by));
      if (s.again != null) { if (!arr(s.again)) E.push(w + ': "again" should be a list'); else s.again.forEach(function (a) { if (!a || !D.test(a.date || '') || !T.test(a.time || '')) E.push(w + ': each "again" needs a "date" (YYYY-MM-DD) and a "time" (HH:MM)'); }); }
      if (s.bookingId && !bk[s.bookingId]) E.push(w + ': bookingId "' + s.bookingId + '" is not in "bookings"');
      (arr(s.route) ? s.route : []).forEach(function (r, n) { ['depart', 'arrive'].forEach(function (k) { if (r && r[k] != null && !T.test(r[k])) E.push(w + '.route[' + n + ']: "' + k + '" should be HH:MM, got ' + JSON.stringify(r[k])); }); });
      if (s.stayId && !st[s.stayId]) E.push(w + ': stayId "' + s.stayId + '" is not in "stays"');
      if (s.toStay && !st[s.toStay]) E.push(w + ': toStay "' + s.toStay + '" is not in "stays"');
      if (s.placeId && !pl[s.placeId]) E.push(w + ': placeId "' + s.placeId + '" is not in "places"');
    }
    o.days.forEach(function (d, i) {
      var w = 'days[' + i + ']';
      if (!d || typeof d !== 'object') { E.push(w + ': not an object'); return; }
      if (!D.test(d.date || '')) E.push(w + ': "date" should be YYYY-MM-DD, got ' + JSON.stringify(d.date));
      if (!d.title) E.push(w + ': missing "title"');
      if (d.stops != null && !arr(d.stops)) E.push(w + ': "stops" should be a list');
      (arr(d.stops) ? d.stops : []).forEach(function (s, j) { stop(s, w + '.stops[' + j + ']'); });
      if (d.geo != null && d.geo !== false && !(arr(d.geo) && d.geo.length === 2 && typeof d.geo[0] === 'number' && typeof d.geo[1] === 'number')) E.push(w + '.geo: should be [latitude, longitude], or false');
      if (d.wet) {
        if (!arr(d.wet.stops)) E.push(w + '.wet: missing "stops"');
        else d.wet.stops.forEach(function (s, j) { stop(s, w + '.wet.stops[' + j + ']'); });
        if (d.wet.drop != null && !arr(d.wet.drop)) E.push(w + '.wet: "drop" should be a list of stop ids');
      }
      if (d.choice) {
        if (d.choice.at != null && !(arr(d.stops) ? d.stops : []).some(function (s) { return s && s.id === d.choice.at; })) E.push(w + '.choice: "at" should be the id of one of the stops in this day, got ' + JSON.stringify(d.choice.at));
        if (!arr(d.choice.options) || d.choice.options.length < 2) E.push(w + '.choice: needs at least two "options"');
        else d.choice.options.forEach(function (op, k) {
          var wo = w + '.choice.options[' + k + ']';
          if (!op.key) E.push(wo + ': missing "key"');
          (arr(op.stops) ? op.stops : (E.push(wo + ': missing "stops"'), [])).forEach(function (s, j) { stop(s, wo + '.stops[' + j + ']'); });
        });
      }
    });
    (arr(o.flights) ? o.flights : []).forEach(function (f, i) {
      if (!arr(f.legs) || !f.legs.length) { E.push('flights[' + i + ']: missing "legs"'); return; }
      f.legs.forEach(function (l, j) {
        var w = 'flights[' + i + '].legs[' + j + ']';
        if (!l.from || !l.to) E.push(w + ': needs "from" and "to"');
        if (!/^\d{4}-\d{2}-\d{2}T\d{1,2}:\d{2}/.test(l.depart || '') || !/^\d{4}-\d{2}-\d{2}T\d{1,2}:\d{2}/.test(l.arrive || '')) E.push(w + ': "depart"/"arrive" should look like 2027-04-06T10:05');
      });
    });
    return E;
  }

  /* An update file changes part of a trip: whole days (matched by date), and items matched by id. */
  function applyPatch(trip, p) {
    var V = version(p); if (V.length) return { errs: V };
    if (p.tripId && trip.id && p.tripId !== trip.id) return { errs: ['this update is for the trip "' + p.tripId + '", but the loaded trip is "' + trip.id + '"'] };
    var t = JSON.parse(JSON.stringify(trip)), changes = [];
    function short(d) { var m = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']; return +d.slice(8, 10) + ' ' + m[+d.slice(5, 7) - 1]; }
    var rm = p.remove || {};
    (rm.days || []).forEach(function (d) { var n = t.days.length; t.days = t.days.filter(function (x) { return x.date !== d; }); if (t.days.length < n) changes.push('removed ' + short(d)); });
    (arr(p.days) ? p.days : []).forEach(function (d) {
      var i = -1; t.days.forEach(function (x, k) { if (x.date === d.date) i = k; });
      if (i >= 0) { t.days[i] = d; changes.push(short(d.date || '0000-01-01')); }
      else { t.days.push(d); t.days.sort(function (a, b) { return a.date < b.date ? -1 : 1; }); changes.push('new day ' + short(d.date || '0000-01-01')); }
    });
    if (rm.stops) t.days.forEach(function (d) {
      var keep = function (s) { return rm.stops.indexOf(s.id) < 0; };
      d.stops = (d.stops || []).filter(keep);
      if (d.wet) d.wet.stops = (d.wet.stops || []).filter(keep);
      if (d.choice) d.choice.options.forEach(function (o) { o.stops = (o.stops || []).filter(keep); });
    });
    if (rm.stops && rm.stops.length) changes.push(rm.stops.length + ' stop' + (rm.stops.length > 1 ? 's' : '') + ' removed');
    [['bookings', 'id'], ['stays', 'id'], ['flights', 'id'], ['packing', 'group'], ['contacts', 'n']].forEach(function (kv) {
      var k = kv[0], key = kv[1];
      if (!arr(t[k])) t[k] = [];
      if (rm[k]) { var n = t[k].length; t[k] = t[k].filter(function (x) { return rm[k].indexOf(x[key]) < 0; }); if (t[k].length < n) changes.push(k + ': ' + (n - t[k].length) + ' removed'); }
      if (!arr(p[k])) return;
      p[k].forEach(function (item) {
        var i = -1; t[k].forEach(function (x, j) { if (x[key] === item[key]) i = j; });
        if (i >= 0) t[k][i] = item; else t[k].push(item);
      });
      changes.push(k === 'packing' ? 'packing list' : k + ' (' + p[k].length + ')');
    });
    if (p.places) { t.places = t.places || {}; Object.keys(p.places).forEach(function (k) { t.places[k] = p.places[k]; }); changes.push('places'); }
    (rm.places || []).forEach(function (k) { if (t.places) delete t.places[k]; });
    if (p.ui) { var loc = Object.assign({}, (t.ui || {}).local || {}, p.ui.local || {}); t.ui = Object.assign({}, t.ui || {}, p.ui); t.ui.local = loc; changes.push('labels'); }
    if (p.notes) { t.notes = Object.assign({}, t.notes || {}, p.notes); changes.push('notes'); }
    if (p.food) { t.food = Object.assign({}, t.food || {}, p.food); changes.push('food cards'); }
    if (p.sos) { t.sos = p.sos; changes.push('SOS'); }
    if (p.trip) { t.trip = Object.assign({}, t.trip, p.trip); changes.push('trip details'); }
    var errs = checkTrip(t);
    return errs.length ? { errs: errs } : { trip: t, changes: changes };
  }
  /* What an update will do, in plain words, for the confirmation screen. */
  function describePatch(trip, p) {
    var L = [], rm = p.remove || {};
    function short(d) { var m = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']; return d ? +d.slice(8, 10) + ' ' + m[+d.slice(5, 7) - 1] : '?'; }
    function has(list, key, v) { return (arr(list) ? list : []).some(function (x) { return x && x[key] === v; }); }
    (arr(p.days) ? p.days : []).forEach(function (d) { L.push(['📅', short(d.date) + ' · ' + (d.title || ''), has(trip.days, 'date', d.date) ? 'replaces this day' : 'adds this day']); });
    (rm.days || []).forEach(function (d) { L.push(['📅', short(d), 'removes this day']); });
    [['bookings', 'id', '🎟️', 'booking'], ['stays', 'id', '🏨', 'stay'], ['flights', 'id', '✈️', 'flight'], ['packing', 'group', '🧳', 'packing group'], ['contacts', 'n', '👤', 'contact']].forEach(function (k) {
      (arr(p[k[0]]) ? p[k[0]] : []).forEach(function (x) {
        var name = x.title || x.name || x.group || x.n || x.airline || x[k[1]];
        L.push([k[2], name, has(trip[k[0]], k[1], x[k[1]]) ? 'replaces this ' + k[3] : 'adds this ' + k[3]]);
      });
      (rm[k[0]] || []).forEach(function (v) { L.push([k[2], v, 'removes this ' + k[3]]); });
    });
    if (rm.stops && rm.stops.length) L.push(['📍', rm.stops.length + ' stop' + (rm.stops.length > 1 ? 's' : ''), 'removed']);
    if (p.places) L.push(['🗺️', Object.keys(p.places).length + ' place card' + (Object.keys(p.places).length > 1 ? 's' : ''), 'added or updated']);
    if (p.ui) L.push(['🔤', 'Labels and language', 'updated']);
    if (p.food) L.push(['🥗', 'Food cards', 'updated']);
    if (p.sos) L.push(['🆘', 'Emergency numbers', 'replaced']);
    if (p.trip) L.push(['🧭', 'Trip details', 'updated']);
    return L;
  }
  /* Builds an update file holding just some parts of a trip. */
  function makePatch(trip, parts) {
    var out = { waycraft: 'patch', format: FORMAT, tripId: trip.id, title: parts.title || '' };
    if (!out.title) delete out.title;
    if (parts.days) out.days = trip.days.filter(function (d) { return parts.days.indexOf(d.date) >= 0; });
    ['bookings', 'stays', 'flights', 'packing', 'contacts'].forEach(function (k) { if (parts[k]) out[k] = trip[k] || []; });
    if (parts.days || parts.places) {
      var used = {}; JSON.stringify(out.days || [], function (k, v) { if (k === 'placeId' && typeof v === 'string') used[v] = 1; return v; });
      var pl = {}; Object.keys(trip.places || {}).forEach(function (k) { if (parts.places || used[k]) pl[k] = trip.places[k]; });
      if (Object.keys(pl).length) out.places = pl;
    }
    return out;
  }
  function parse(text) {
    try { return { o: JSON.parse(text) }; }
    catch (e) {
      var m = /position (\d+)/.exec(e.message), where = '';
      if (m) where = ' (line ' + text.slice(0, +m[1]).split('\n').length + ')';
      return { err: ['not valid JSON' + where + ': ' + e.message] };
    }
  }
  return { FORMAT: FORMAT, isPatch: isPatch, checkTrip: checkTrip, applyPatch: applyPatch, describePatch: describePatch, makePatch: makePatch, parse: parse };
})();
</script>
<script>
/* Loader: find a trip, check it, then start the app. Nothing personal is stored in this file.
   Shows the launch screen when there is no trip, when the trip has problems, or once it is over. */
(function () {
  var MARK = '__MARK__', LOGO = '__LOGO__';
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }

  var checkTrip = WC.checkTrip, parse = WC.parse;
  function today(o) {
    var at = /[#&]at=(\d{4}-\d{2}-\d{2})/.exec(location.hash); if (at) return at[1];
    try { return new Intl.DateTimeFormat('en-CA', { timeZone: (o.ui && o.ui.timezone) || undefined }).format(new Date()); }
    catch (e) { var d = new Date(); return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2); }
  }
  function endOf(o) { var e = (o.trip && o.trip.end) || ''; var last = o.days[o.days.length - 1].date; return e > last ? e : last; }
  function boot(o) {
    window.__TRIP = o;
    document.getElementById('app').innerHTML = '';
    var src = document.getElementById('app-src'), sc = document.createElement('script');
    sc.textContent = src.textContent; document.body.appendChild(sc);
  }
  function docsUrl() {
    try { if (window.Native && window.Native.docsUrl) { var u = window.Native.docsUrl(); if (u) return u; } } catch (e) {}
    if (/\.github\.io$/.test(location.hostname)) return new URL('../', location.href).href;
    return '';
  }

  var text = null;
  try { if (window.Native && window.Native.getTrip) text = window.Native.getTrip(); } catch (e) {}
  var embedded = false;
  if (!text) { var em = document.getElementById('trip-embed'); if (em && em.textContent.trim()) { text = em.textContent; embedded = true; } }
  if (!text) { try { text = localStorage.getItem('trip-data'); } catch (e) {} }
  if (text) {
    var p = parse(text), errs = p.err || checkTrip(p.o);
    /* Android hands over an update file (one day, the packing list…) here; apply it to the saved trip. */
    var upd = null; try { if (!errs.length && window.Native && window.Native.takePatch) upd = window.Native.takePatch(); } catch (e) {}
    if (upd) {
      var q = parse(upd), r = q.err ? { errs: q.err } : WC.applyPatch(p.o, q.o);
      if (r.trip) window.__WC_PENDING = { trip: r.trip, title: q.o.title || '', lines: WC.describePatch(p.o, q.o), msg: 'Updated: ' + r.changes.join(', ') };
      else window.__WC_ERRS = ['The update was not applied:'].concat(r.errs);
    }
    if (!errs.length) {
      if (embedded || today(p.o) <= endOf(p.o)) { try { boot(p.o); return; } catch (e) { console.error(e); errs = ['the app could not open it: ' + e.message]; } }
      else { launch({ prev: p.o }); return; }
    }
    launch({ errs: errs });
    return;
  }
  launch({});

  function launch(opt) {
    var app = document.getElementById('app'), url = docsUrl(), prev = opt.prev;
    var name = prev && ((prev.trip && prev.trip.name) || (prev.ui && prev.ui.appTitle));
    var h = '<div class="imp">'
      + '<img class="imp-logo" src="' + LOGO + '" alt="">'
      + '<h1>Waycraft</h1>'
      + (prev ? '<p class="imp-sub">Your trip' + (name ? ' to <b>' + esc(name) + '</b>' : '') + ' is over. Ready for the next one?</p>'
              : '<p class="imp-sub">Your trip, day by day. Works offline. Your file stays on this device.</p>')
      + (url ? '<a class="ai-banner" href="' + esc(url) + '" target="_blank" rel="noopener"><span class="ai-mark">' + MARK + '</span>'
             + '<span class="ai-txt"><b>Build with <span class="ai-a">A</span>·<span class="ai-i">I</span></b>'
             + '<small><span class="ai-a">A</span>utomate what <span class="ai-i">I</span> decide</small>'
             + '<em>Plan a trip with any AI chat, then load the file here.</em></span></a>' : '')
      + '<div class="imp-err" id="imp-err" role="alert"></div>'
      + '<div class="imp-paste" id="imp-paste" hidden><textarea id="imp-text" rows="7" placeholder="{ &quot;trip&quot;: … }"></textarea><button class="bigbtn" id="imp-go">Load pasted trip</button></div>'
      + '<div class="imp-btns">'
      + (url ? '<a class="ib" href="' + esc(url) + '" target="_blank" rel="noopener"><span class="ib-i ai-mini">' + MARK + '</span>Build with A·I</a>' : '')
      + '<label class="ib" id="imp-load"><span class="ib-i">📂</span>Load JSON<input id="imp-file" type="file" accept=".json,application/json" hidden></label>'
      + '<button class="ib" id="imp-ptog"><span class="ib-i">📋</span>Paste JSON</button>'
      + (prev ? '<button class="ib" id="imp-prev"><span class="ib-i">🕘</span>Previous trip</button>' : '')
      + '</div></div>';
    app.innerHTML = h;
    var err = document.getElementById('imp-err');
    function showErrs(list) {
      err.innerHTML = list.length ? '<b>This trip file has ' + list.length + ' problem' + (list.length > 1 ? 's' : '') + ':</b><ul>'
        + list.slice(0, 25).map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>'
        + (list.length > 25 ? '<p>…and ' + (list.length - 25) + ' more.</p>' : '')
        + '<p class="imp-hint">Paste these lines back to the AI and ask it to fix them and send the whole file again.</p>' : '';
    }
    if (opt.errs) showErrs(opt.errs);
    function take(t) {
      var p = parse(t), list = p.err || (WC.isPatch(p.o) ? ['this is an update for part of a trip (a day, the packing list…). Load the whole trip first, then open the update from the Pack tab.'] : checkTrip(p.o));
      if (list.length) { showErrs(list); err.scrollIntoView({ behavior: 'smooth', block: 'center' }); return; }
      if (window.Native && window.Native.importTrip) { window.Native.importTrip(t); return; }
      try { localStorage.setItem('trip-data', t); } catch (e) {}
      boot(p.o);
    }
    if (window.Native && window.Native.pickTrip) {
      document.getElementById('imp-load').addEventListener('click', function (ev) { ev.preventDefault(); window.Native.pickTrip(); });
    }
    document.getElementById('imp-file').addEventListener('change', function (ev) {
      var f = ev.target.files[0]; if (!f) return; var r = new FileReader(); r.onload = function () { take(r.result); }; r.readAsText(f);
    });
    document.getElementById('imp-ptog').addEventListener('click', function () {
      var box = document.getElementById('imp-paste'); box.hidden = !box.hidden; if (!box.hidden) document.getElementById('imp-text').focus();
    });
    document.getElementById('imp-go').addEventListener('click', function () { take(document.getElementById('imp-text').value); });
    if (prev) document.getElementById('imp-prev').addEventListener('click', function () { boot(prev); });
  }
})();
if ('serviceWorker' in navigator && /^https?:$/.test(location.protocol) && !window.Native) {
  navigator.serviceWorker.register('sw.js').catch(function () {});
}
</script>
"""

IMPORT_CSS = """
<style>
.imp { max-width: 560px; margin: 0 auto; padding: 36px 20px 40px; text-align: center; min-height: 100vh; box-sizing: border-box; display: flex; flex-direction: column; }
.imp-logo { width: 132px; height: 132px; border-radius: 32px; margin: 8px auto 0; box-shadow: 0 6px 24px rgba(31,42,68,.14); }
.imp h1 { font-family: var(--mincho, serif); font-size: 40px; margin: 14px 0 4px; color: var(--ink, #1F2A44); }
.imp-sub { font-size: 18px; color: var(--body, #444); margin: 0 0 22px; }
.ai-banner { display: flex; align-items: center; gap: 16px; text-align: left; text-decoration: none; color: #fff; background: #0F2242;
  border-radius: 22px; padding: 18px 20px; border: 3px solid transparent;
  background: linear-gradient(#0F2242, #0F2242) padding-box, linear-gradient(90deg, #4FC3F7, #FF8A80) border-box; }
.ai-banner:active { transform: scale(.99); }
.ai-mark { flex: 0 0 auto; width: 92px; height: 92px; }
.ai-mark svg, .ai-mini svg { width: 100%; height: 100%; display: block; }
.ai-txt { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.ai-txt b { font-size: 26px; line-height: 1.1; }
.ai-txt small { font-size: 18px; color: #fff; }
.ai-txt em { font-style: normal; font-size: 14px; color: #B8C4DC; margin-top: 4px; }
.ai-a { color: #4FC3F7; font-weight: 800; } .ai-i { color: #FF8A80; font-weight: 800; font-style: italic; }
.imp-err { text-align: left; color: #B3261E; font-size: 15px; margin-top: 14px; }
.imp-err ul { margin: 6px 0; padding-left: 20px; font: 13px/1.45 ui-monospace, monospace; color: #5a1a14; word-break: break-word; }
.imp-hint { color: var(--body, #444); }
.imp-paste { margin-top: 16px; text-align: left; }
.imp-paste textarea { width: 100%; box-sizing: border-box; font: 14px/1.4 ui-monospace, monospace; border-radius: 12px; border: 2px solid var(--line, #ccc); padding: 10px; }
.imp-paste .bigbtn { width: 100%; margin-top: 8px; }
.imp-btns { margin-top: auto; padding-top: 28px; display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.ib { display: flex; align-items: center; justify-content: center; gap: 8px; min-height: 56px; padding: 8px 12px; border-radius: 16px;
  border: 2px solid var(--line, #d9d0bf); background: var(--paper, #FFFDF8); color: var(--ink, #1F2A44); font-weight: 700; font-size: 16px; line-height: 1.2;
  font-family: inherit; text-decoration: none; cursor: pointer; box-sizing: border-box; }
.ib-i { font-size: 20px; line-height: 1; }
.ai-mini { width: 26px; height: 26px; border-radius: 7px; background: #0F2242; padding: 2px; box-sizing: border-box; }
html.hc .ib { border-color: #000; }
</style>
"""

MANIFEST = {"name": "Trip", "short_name": "Trip", "start_url": ".", "scope": ".", "display": "standalone",
            "background_color": "#F4EEE2", "theme_color": "#1F2A44",
            "icons": [{"src": "icon.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]}

SW = """const CACHE = 'trip-v2';
const CORE = ['./', 'index.html', 'manifest.webmanifest', 'icon.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(CORE))); self.skipWaiting(); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k))))); self.clients.claim(); });
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(fetch(e.request).then(r => { const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); return r; })
    .catch(() => caches.match(e.request, { ignoreSearch: true }).then(r => r || caches.match('index.html'))));
});
"""


LLMS = """# Waycraft

> Waycraft is an offline trip app (Android and web). It has no AI inside: it displays one JSON trip file.
> To help someone plan a trip, interview them, agree a day-by-day plan, then write that file.

- [Prompt](docs/PROMPT.md): how to run the conversation and the rules (never invent booking refs, codes or phone numbers)
- [Trip format](docs/TRIP_FORMAT.md): every field, with examples
- [JSON Schema](docs/trip.schema.json): for checking the output
- [Update schema](docs/update.schema.json): for files that change part of a trip
- [Sample trip](docs/sample-trip.json): a complete made-up trip
"""


BOOT = '\nrender();\ncheckHash();'


def with_beta(src):
    """Waycraft Beta: the same app with web/beta/ laid over it. The main build never includes it."""
    read = lambda f: open(os.path.join(HERE, 'beta', f), encoding='utf-8').read()
    assert src.count(BOOT) == 1 and src.count('</style>') >= 1
    return src.replace('</style>', '</style>\n<style>\n' + read('beta.css') + '</style>', 1).replace(BOOT, '\n' + read('beta.js') + BOOT)


def page(embed_json=None, beta=False):
    src = open(os.path.join(HERE, 'app.src.html'), encoding='utf-8').read()
    if beta:
        src = with_beta(src)
    icons = json.load(open(os.path.join(HERE, 'icons.json'), encoding='utf-8'))
    js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    src = src.replace('__ICONS__', js(icons))
    embed = ''
    if embed_json is not None:
        embed = '<script type="application/json" id="trip-embed">' + js(embed_json) + '</script>\n'
    return src + IMPORT_CSS + embed + LOADER.replace("'__MARK__'", js(brand.mark_svg())).replace("'__LOGO__'", js(logo_uri()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--embed', help='trip JSON to bake in (private output only)')
    ap.add_argument('--out', help='output HTML file when embedding')
    ap.add_argument('--beta', action='store_true', help='with --embed: use the Waycraft Beta look')
    ap.add_argument('--fragment', action='store_true', help='omit <html>/<head> (for hosts that add their own)')
    a = ap.parse_args()
    if a.embed:
        trip = json.load(open(a.embed, encoding='utf-8'))
        body = page(trip, a.beta)
        title = (trip.get('ui') or {}).get('appTitle', 'Trip')
        html = ('<title>' + title + '</title>\n' + body) if a.fragment else HEAD.replace('<title>Trip</title>', '<title>' + title + '</title>') + body + '\n</body>\n</html>\n'
        html = html.replace('<link rel="manifest" href="manifest.webmanifest">\n', '').replace('<link rel="icon" href="icon.png" type="image/png">\n', '')
        open(a.out, 'w', encoding='utf-8').write(html)
        print('wrote', a.out, '(private: contains trip data)')
        return
    root = os.path.join(HERE, '..')
    dist = os.path.join(HERE, 'dist')
    if os.path.isdir(dist):
        shutil.rmtree(dist)
    app = os.path.join(dist, 'app')
    os.makedirs(app)
    # the app itself, under /app/
    open(os.path.join(app, 'index.html'), 'w', encoding='utf-8').write(HEAD + page() + '\n</body>\n</html>\n')
    json.dump(MANIFEST, open(os.path.join(app, 'manifest.webmanifest'), 'w'), indent=1)
    open(os.path.join(app, 'sw.js'), 'w').write(SW)
    shutil.copy(os.path.join(HERE, 'icon.png'), os.path.join(app, 'icon.png'))
    # the "Build with A·I" page at the root, with the docs an AI reads
    site = open(os.path.join(HERE, 'site', 'index.html'), encoding='utf-8').read()
    site = site.replace('{{BANNER}}', brand.files()['banner.svg'].replace(' width="1200" height="420"', ''))
    open(os.path.join(dist, 'index.html'), 'w', encoding='utf-8').write(site)
    shutil.copytree(os.path.join(HERE, 'site', 'vendor'), os.path.join(dist, 'vendor'))
    docs = os.path.join(dist, 'docs')
    shutil.copytree(os.path.join(root, 'docs'), docs)
    shutil.copy(os.path.join(root, 'trips', 'sample-trip.json'), os.path.join(docs, 'sample-trip.json'))
    os.makedirs(os.path.join(dist, 'trips'))
    shutil.copy(os.path.join(root, 'trips', 'sample-trip.json'), os.path.join(dist, 'trips', 'sample-trip.json'))
    shutil.copytree(os.path.join(root, 'brand'), os.path.join(dist, 'brand'), ignore=shutil.ignore_patterns('*.py', '__pycache__'))
    open(os.path.join(dist, 'llms.txt'), 'w', encoding='utf-8').write(LLMS)
    open(os.path.join(dist, '.nojekyll'), 'w').write('')
    # copy into the Android app's assets so the APK ships the same build
    assets = os.path.join(root, 'android', 'app', 'src', 'main', 'assets', 'web')
    if os.path.isdir(os.path.dirname(os.path.dirname(assets))):
        os.makedirs(assets, exist_ok=True)
        shutil.copy(os.path.join(app, 'index.html'), os.path.join(assets, 'index.html'))
    # Waycraft Beta: a second app that installs next to the first
    beta = os.path.join(root, 'android', 'app', 'src', 'beta', 'assets', 'web')
    os.makedirs(beta, exist_ok=True)
    open(os.path.join(beta, 'index.html'), 'w', encoding='utf-8').write(HEAD + page(beta=True) + '\n</body>\n</html>\n')
    print('wrote', dist)


if __name__ == '__main__':
    main()
