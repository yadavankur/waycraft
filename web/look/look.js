/* The Day screen, date strip and Trip tab.
   build_web.py adds this file to app.src.html just before the first render, and it replaces the older versions of these views there.
   The plan, the taps and every sheet live in app.src.html; this file only decides what is drawn. */
document.documentElement.classList.add('day-v2');
Object.assign(S, { ed: false, edT: 0, fl: false, cal: false, sx: null, sxDay: -1, sure: 0 });
const bt = (cls, label, fn, al) => '<button class="' + cls + '"' + (al ? ' aria-label="' + esc(al) + '"' : '') + ' ' + act(fn) + '>' + label + '</button>';
const goOff = s => hm(s.time) - (s.travel ? s.travel.minutes + (s.travel.bufferMinutes || 0) : 0);
const emoOf = s => s.emoji || EMO[s.type] || '📍';
const shortT = s => s.title.replace(/ \(.*\)$/, '');
const openStop = (di, s) => set({ sheet: { kind: 'stop', di, id: s.id } });
const canSkip = s => !rides(s) && !['flight', 'hotel', 'checkout'].includes(s.type) && entityOf(s).status !== 'booked';
const jnB = (t, lang) => t ? ' <span class="jn" lang="' + (lang || UI.lang) + '">' + rbh(t, lang) + '</span>' : '';

/* ---------- date strip ----------
   Up to 8 days: a plain row. Longer: it scrolls, days are grouped by where you sleep (day.base, or the stay's area), and a button shows them all. */
const LONG = days.length > 8;
const baseOf = d => d.base || ((D.stays.filter(x => x.checkIn.slice(0, 10) <= d.date && d.date < x.checkOut.slice(0, 10)).pop() || {}).area || '').split(',')[0];
const PLACES = []; days.forEach((d, i) => { const a = baseOf(d), g = PLACES[PLACES.length - 1]; if (g && (!a || !g.n || g.n === a)) { g.d.push(i); g.n = g.n || a; } else PLACES.push({ n: a, d: [i] }); });
function dayBtn(i, selIdx, todayIdx, before) {
  const d = days[i], q = dp(d.date), past = todayIdx >= 0 ? i < todayIdx : !before, b = past ? null : badWx(d);
  return '<button class="' + [i === todayIdx ? 'today' : past ? 'past' : '', i === selIdx ? 'sel' : ''].join(' ') + '" aria-label="' + q.long + ', ' + esc(titleOf(d)) + (b ? '. ' + esc(b.txt) : '') + '"' + (i === selIdx ? ' aria-current="date"' : '') + ' ' + act(() => { S.cal = false; S.sxDay = -1; goDay(i, i > selIdx ? 'l' : 'r'); }) + '><span class="wk">' + q.wk + '</span><span class="num">' + q.d + '</span><span class="de2' + (b ? ' two' : '') + '" aria-hidden="true"><i>' + (d.emoji || '·') + '</i>' + (b ? '<i class="w">' + b.e + '</i>' : '') + '</span></button>';
}
function strip2(selIdx, C) {
  const cell = i => dayBtn(i, selIdx, C.todayIdx, C.before), names = PLACES.length > 1;
  if (!LONG) return '<div class="strip" style="grid-template-columns:repeat(' + days.length + ',minmax(0,1fr))">' + days.map((d, i) => cell(i)).join('') + '</div>';
  const span = g => { const a = dp(days[g.d[0]].date), z = dp(days[g.d[g.d.length - 1]].date); return a.d + (a.mo !== z.mo ? ' ' + a.mo : '') + (g.d.length > 1 ? ' to ' + z.d : '') + ' ' + z.mo; };
  return '<div class="strip long"><div class="sc" id="stsc">' + PLACES.map(g => '<div class="gp">' + (names ? '<b>' + esc(g.n) + '</b>' : '') + '<div>' + g.d.map(cell).join('') + '</div></div>').join('') + '</div>' + bt('cal' + (S.cal ? ' on' : ''), icon('CalendarDays', 26, 2.2), () => { S.cal = !S.cal; render(); }, S.cal ? 'Close all days' : 'All days') + '</div>'
    + (S.cal ? '<div class="allc">' + PLACES.map(g => '<p>' + (names ? '<b>' + esc(g.n) + '</b>, ' : '') + span(g) + '</p><div>' + g.d.map(cell).join('') + '</div>').join('') + '</div>' : '');
}
function placeStrip() {
  const sc = document.getElementById('stsc'); if (!sc) return;
  const d = selDay();
  if (S.sxDay !== d) { const el = sc.querySelector('.sel'); if (el) sc.scrollLeft = el.getBoundingClientRect().left - sc.getBoundingClientRect().left + sc.scrollLeft - (sc.clientWidth - el.offsetWidth) / 2; S.sxDay = d; S.sx = sc.scrollLeft; } else if (S.sx != null) sc.scrollLeft = S.sx;
  sc.addEventListener('scroll', () => { S.sx = sc.scrollLeft; }, { passive: true });
  sc.addEventListener('touchstart', e => { tx = null; e.stopPropagation(); }, { passive: true }); // scrolling the dates isn't a swipe to the next day
}

/* ---------- the pencil ---------- */
function setEdit(on) { S.ed = on; S.edT = Date.now(); S.sure = 0; render(); }
const pencil = () => S.ed ? bt('pen on', 'Done', () => setEdit(false)) : bt('pen', '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20l1-4.5L16.2 4.3a1.8 1.8 0 0 1 2.6 0l.9.9a1.8 1.8 0 0 1 0 2.6L8.500 19z"/><path d="M14 6.500l3.500 3.500"/></svg>', () => setEdit(true), 'Change the plan');
document.addEventListener('pointerdown', () => { if (S.ed) S.edT = Date.now(); }, true);
setInterval(() => { if (S.ed && !S.sheet && Date.now() - S.edT > 60000) { setEdit(false); } }, 5000);
{ const old = goDay; goDay = function (i, dir) { if (i !== selDay()) { S.ed = false; S.cal = false; } old(i, dir); }; }
/* Swapping the same two stops back again cancels the swap instead of adding a second one. */
{ const old = doSwap; doSwap = function (di, a, b) { const L = S.swap[days[di].date] || [], z = L[L.length - 1]; if (z && z.includes(a) && z.includes(b)) unSwap(di, L.length - 1); else old(di, a, b); }; }

function resetDay(di) {
  const dt = days[di].date, all = rawStops(di).map(x => x.id), ids = all.filter(id => S.left[id] || S.here[id] || S.legs[id]);
  ids.slice().reverse().forEach(unHere); unLeft(ids);
  const drop = (o, ks) => { const c = Object.assign({}, o); ks.forEach(k => { delete c[k]; }); return c; };
  set({ legs: drop(S.legs, all), skip: drop(S.skip, all), swap: drop(S.swap, [dt]), early: drop(S.early, [dt]) }); setEdit(false); flash('Back to the original plan');
}
/* Everything you changed on this day, each with its own way back. */
function changesBox(di, R) {
  const d = days[di], dt = d.date, raw = rawStops(di), L = [], T = id => { const x = raw.find(y => y.id === id); return x ? esc(shortT(x)) : ''; };
  raw.filter(x => S.skip[x.id]).forEach(x => L.push([(S.again[x.id] ? 'Moved to ' + shortDay(S.again[x.id]) : 'Skipped') + ': ' + esc(shortT(x)), 'Undo', () => { set(bringBack(x.id)); flash('Back in the plan'); }]));
  (S.swap[dt] || []).forEach((p, k) => L.push(['Swapped ' + T(p[0]) + ' and ' + T(p[1]), 'Undo', () => unSwap(di, k)]));
  (S.early[dt] || []).forEach(q => L.push(['Going early after ' + T(q.id) + ', up to ' + dur(q.m), 'Undo', () => { dropEarly(q.id); set({}); flash('Back to the planned times'); }]));
  if (d.choice && S.choice[dt]) { const o = d.choice.options.find(x => x.key === S.choice[dt]), gone = o && o.stops.some(s => S.left[s.id] || S.here[s.id] || S.legs[s.id]); if (o && !gone) L.push(['You picked ' + esc(o.label), 'Change', () => { const c = Object.assign({}, S.choice); if (d.choice.at) { delete c[dt]; S.dcOpen[dt] = true; } else c[dt] = ''; set({ choice: c }); }]); }
  const u = lastTap(R); if (u) L.push([u[0], 'Undo', u[1]]);
  return '<section class="chg"><h2>Changed ' + (di === clock().todayIdx ? 'today' : 'on this day') + '</h2>' + (L.length ? L.map(x => '<div class="cr"><span>' + x[0] + '</span>' + bt('', x[1], x[2], x[1] + ': ' + x[0].replace(/<[^>]+>/g, '')) + '</div>').join('') : '<p>Nothing yet. This is the plan as it was made.</p>')
    + (d.wet ? '<div class="cr"><span>☔ Use the wet-weather plan</span><button class="sw2" role="switch" aria-checked="' + wetOn(d) + '" aria-label="Use the wet-weather plan" ' + act(() => flipWet(d)) + '><i></i></button></div>' : '')
    + (L.length ? bt('rst', S.sure ? 'Tap again to undo all of today’s changes'.replace('today', di === clock().todayIdx ? 'today' : 'this day') : 'Put the whole day back', () => { if (S.sure) resetDay(di); else { S.sure = 1; render(); } }) : '') + '</section>';
}
/* The last thing you told the app about today: [text, undo]. */
function lastTap(R) {
  const s = R.anchor; if (!s) return null; const h = S.here[s.id], L = lf(s), t = esc(shortT(s));
  if (L && L.eta) return [t + ', on the way', () => legUndo(s)];
  if (L) return [t + (L.d ? (rides(s) ? ', arrived ' : ', done ') + fmt(L.at) : rides(s) ? ', running late' : ', until ' + fmt(L.at)), () => unLeft([s.id])];
  return h ? [t + ', here since ' + fmt(h.at), () => unHere(s.id)] : null;
}
const tapAge = R => { const s = R.anchor; if (!s) return 999; const L = lf(s), h = S.here[s.id], a = L && L.d ? L.at : h && !L ? h.at : null; return a == null ? 0 : tripNow().min - a; };

/* ---------- where the map should go ----------
   Until you're off the last train: that station. After it: the place itself, on foot. So the map never invents its own last leg. */
function mapTo(di, s) {
  const L = stopsOf(di).filter(x => !S.skip[x.id]), i = L.findIndex(x => x.id === s.id), pr = L[i - 1], line = x => { let k = -1; (x.route || []).forEach((q, j) => { if (q.line) k = j; }); return k; };
  const r = !rides(s) && line(s) < 0 && pr && rides(pr) && line(pr) >= 0 && !S.here[s.id] ? pr : s, R = r.route || [], k = line(r), g = prog(r), MO = { walk: 'walking', taxi: 'driving', train: 'transit', bus: 'transit' };
  const aim = x => { const q = destOf(x), g = spot(x); return q !== x.title ? q : g ? g.join(',') : null; }; // a bare title is often a phrase no map can find
  const url = (q, m) => q && 'https://www.google.com/maps/dir/?api=1&destination=' + encodeURIComponent(q) + (m ? '&travelmode=' + m : '');
  if (k >= 0) {
    const st = R[k], off = g ? g.at[legsOf(r).indexOf(st)] != null : isDone(r) || !!S.here[s.id] || (isToday(r) && tripNow().min >= legRun(r).filter(o => o.st.line).pop().to);
    if (!off) { const bus = st.mode === 'bus', ja = UI.lang === 'ja' && st.toJa; return { url: url(bus ? st.toJa || st.to : ja ? st.toJa.replace(/駅$/, '') + '駅' : st.to + ' Station', 'transit'), name: st.to + (bus || / station$/i.test(st.to) ? '' : ' Station') }; }
    const to = r !== s || !rides(s) || s.toStay ? s : L.slice(i + 1).find(x => !rides(x)) || s, nx = R[k + 1];
    return { url: url(aim(to), (nx && MO[nx.mode]) || 'walking'), name: to.toStay && rides(to) ? 'your stay' : shortT(to) };
  }
  return { url: url(aim(s), s.travel && MO[s.travel.mode]), name: shortT(s) };
}
const mapBtn = (di, s) => { const m = mapTo(di, s); return !m.url ? '' : '<a href="' + esc(m.url) + '" target="_blank" rel="noopener">🗺️ Map to ' + esc(m.name) + '</a>'; };
/* The same target for the Directions link inside a stop's or a journey's sheet. */
{ const old = renderLayer; renderLayer = function () {
  old(); const q = S.sheet; if (!q || (q.kind !== 'stop' && q.kind !== 'travel')) return;
  const s = stopsOf(q.di).find(x => x.id === q.id), a = s && document.querySelector('#layer a[href*="/maps/dir/"]'); if (!a) return;
  const m = mapTo(q.di, s); if (!m.url) return; a.href = m.url; const w = document.createTreeWalker(a, NodeFilter.SHOW_TEXT); let t; while ((t = w.nextNode())) if (t.nodeValue.includes('Directions in Google Maps')) { t.nodeValue = t.nodeValue.replace('Directions in Google Maps', 'Map to ' + m.name); break; }
}; }

/* ---------- the tile under the now line: what matters this minute ---------- */
function moveUp(di, R) { // you're ahead: what leaving early would do
  const m = bonusOf(di, R), s = R.anchor; if (m < 5 || S.stayOn[s.id]) return null;
  const dt = days[di].date, was = (S.early[dt] || []).reduce((a, x) => a + (x.id === s.id ? x.m : 0), 0), q = { early: Object.assign({}, S.early, { [dt]: (S.early[dt] || []).filter(x => x.id !== s.id).concat([{ id: s.id, m: m + was }]) }) };
  const n0 = R.stops.find(x => x.id === R.next.id), n1 = pretend(q, () => adjust(di)).stops.find(x => x.id === R.next.id); return hm(n0.time) - hm(n1.time) >= 5 ? { q, n: n1 } : null;
}
function skippedBits(list) {
  return list.map(s => '<div class="sk2"><span>' + (S.again[s.id] ? 'Moved to ' + shortDay(S.again[s.id]) : 'You skipped') + '<b>' + emoOf(s) + ' ' + esc(shortT(s)) + '</b></span>' + bt('', 'Put back', () => { set(bringBack(s.id)); flash('Back in the plan'); }, 'Put back ' + s.title) + '</div>').join('');
}
function distBit(di, actS, k, main) {
  const s = heading(actS, k); if (!s || rides(s) || onRide(actS, k, s)) return ''; const n = esc(shortT(s));
  if (locErr === 'denied') return '<p class="ds">Location is blocked for this app in the phone’s settings.</p>';
  if (!S.near) return '<p class="ds">' + bt('', '📏 How far is ' + n + '?', () => nearOn(true)) + '</p>';
  const ok = LOC && Date.now() - LOC.at <= 180000, m = ok ? kmBetween(LOC.p, spot(s)) * 1000 : null;
  if (ok && !main && canHere(s) && !S.here[s.id] && m <= Math.max(s.radius || 100, Math.min(LOC.acc, 150))) return '<p class="ds"><span>📍 You look like you’re at ' + n + '</span>' + bt('', 'I’m here', () => setHere(s, di)) + '</p>';
  return '<p class="ds"><span>📏 ' + (ok ? n + ': ' + awayTxt(s, false) : locErr === 'off' ? 'Turn on location on your phone' : locErr === 'none' ? 'Location doesn’t work here' : 'Finding you…') + '</span>' + bt('', 'Off', () => nearOn(false), 'Turn distance off') + '</p>';
}
const lateBit = R => R.late > 0 ? '<p class="lt">Running ' + dur(R.late) + ' late. ' + (R.back ? 'Back on plan by ' + fmt(R.back.time) + ', ' + esc(shortT(R.back)) + '.' : 'Later stops have moved.') + '</p>' : '';
const undoBit = (R, force, own) => { const u = lastTap(R), a = tapAge(R); return u && (force || (a >= 0 && a <= 15)) ? '<p class="un"><span>' + (own && R.anchor.id === own.id ? 'Wrong tap?' : u[0]) + '</span>' + bt('', 'Undo', u[1], 'Undo: ' + u[0]) + '</p>' : ''; };
const moreRow = (label, fn) => '<div class="ed1"><span>' + label + '</span>' + [10, 20, 30].map(m => bt('', '+' + m, () => fn(m), m + ' more minutes')).join('') + '</div>';

/* A journey: one step at a time, the station to get off at in huge letters. */
function rideTile(s, di, now, R, still) {
  const L = legRun(s), c = L.find(o => o.state === 'cur'), g = prog(s), st = c.st, last = c.j === L.length - 1, nx = L[c.j + 1], end = L[L.length - 1], lv = goOff(s);
  const riding = st.line && !c.wait && (c.on != null || (c.x.depart && now >= hm(c.x.depart) && now < c.to)), aboard = riding || c.wait, gps = S.near && LOC, mins = dur(Math.max(1, Math.round(c.to - now)));
  const nameOf = o => o.st.line ? esc(o.st.line) + ' to ' + esc(o.st.to) : esc(brief(o.st.text));
  const off = last ? (rides(s) ? 'Arrived' : 'I’m here') : st.line ? 'Got off at ' + esc(st.to) : 'Done, next step';
  let h = '';
  if (!g && now < lv) h += '<p class="k">' + esc(shortT(s)) + '. Leave in ' + dur(lv - now) + ', at ' + fmt(lv) + '</p>';
  if (aboard) h += '<p class="k">On the ' + esc(st.line) + ', get off at</p><p class="big">' + esc(st.to) + '</p>' + (st.toJa ? '<p class="ja" lang="' + UI.lang + '">' + rbh(st.toJa) + '</p>' : '')
    + '<p class="s"><b>' + (c.wait ? mins + ' once it’s moving' : c.over >= 2 ? 'Should be there by now. Check the station signs' : c.to - now < 2 ? 'Nearly there' : 'In ' + (c.exact ? '' : 'about ') + mins) + '</b></p>';
  else if (st.line) h += '<p class="k">' + (c.x.depart ? fmt(c.x.depart) + ' train' : 'Take the') + '</p><p class="big m">' + esc(st.line) + jnB(st.lineJa) + '</p>' + (c.x.train ? '<p class="s"><b>' + esc(c.x.train) + '</b></p>' : '') + (st.toward ? '<p class="s">Towards ' + esc(st.toward) + jnB(st.towardJa) + '</p>' : '') + '<p class="s">Get off at <b>' + esc(st.to) + '</b>' + jnB(st.toJa) + (st.mins ? ', ' + dur(st.mins) : '') + '</p>' + (tixNote(s, st) ? '<p class="s">⚠️ ' + esc(tixNote(s, st)) + '</p>' : '');
  else h += (g || now >= lv ? '<p class="k">Now</p>' : '') + '<p class="big m">' + esc(st.text || '') + '</p>' + (st.mins ? '<p class="s">' + dur(st.mins) + '</p>' : '');
  if (seatTxt(c.x)) h += '<p class="s">🎟️ <b>' + esc(seatTxt(c.x)) + '</b></p>';
  const N = L.filter(o => o.st.line).map(o => o.st.to), fr = (L.find(o => o.st.line) || { st: {} }).st.frm, ns = fr ? [fr].concat(N) : N, lab = ns.length > 1 && ns.length < 5 && ns.join('').length < 44; // stations on the line, or plain steps if they don't fit
  if (L.length > 1) h += '<div class="pg2" aria-label="Step ' + (c.j + 1) + ' of ' + L.length + '">' + (lab ? L.filter(o => o.st.line) : L).map(o => '<i class="' + o.state + '"></i>').join('') + '</div>' + (lab ? '<div class="sts">' + ns.map(x => '<span>' + esc(x) + '</span>').join('') + '</div>' : '');
  h += st.line && !aboard && c.on == null ? bt('go', 'On board', () => legTap(s, di, c.j, 'on')) : c.wait && !gps ? bt('go', 'It’s moving', () => legTap(s, di, c.j, 'mv')) : bt('go', off, () => legTap(s, di, c.j, 'off'));
  const two = []; if ((st.line && !aboard) || (c.wait && !gps)) two.push(bt('', off, () => legTap(s, di, c.j, 'off')));
  if (st.showJa) two.push(bt('', '💬 Ask in ' + esc(UI.langName || 'the local language'), () => set({ show: { lines: [{ l: st.showJa, e: st.showEn, size: 40, lang: UI.lang }] } })));
  two.push(mapBtn(di, s));
  two.push(bt('', 'All steps', () => rides(s) ? openStop(di, s) : set({ sheet: { kind: 'travel', di, id: s.id } })));
  h += '<div class="b2">' + two.join('') + '</div>';
  if (nx) h += '<p class="s">Then ' + nameOf(nx) + '</p>';
  const d = Math.round(hm(s.time) - end.to), arr = arrivesThen(s) || !rides(s);
  h += '<p class="s">There ' + about(end.to, end.exact) + (arr && !(c.over >= 2) ? d >= 2 ? ', ' + dur(d) + ' to spare' : d <= -2 ? ', <b>' + dur(-d) + ' after the plan</b>' : ', on time' : '') + '</p>';
  if (S.ed) h += moreRow('This step is late', m => legTap(s, di, c.j, 'late', m)) + (c.j ? '<div class="ed1">' + bt('w', 'Still on: ' + nameOf(L[c.j - 1]), () => legTap(s, di, c.j - 1, 'cur')) + '</div>' : '');
  return '<div class="nt2 ride">' + h + lateBit(R) + (still && !g ? '<p class="un"><span>Still at ' + esc(shortT(still)) + '?</span>' + bt('', '+10 min', () => setLeft(still, di, 10)) + '</p>' : '') + (g ? '<p class="un"><span>Wrong tap?</span>' + bt('', 'Undo', () => legUndo(s), 'Undo the last tap') + '</p>' : '') + '</div>';
}
function nowTile(o) {
  const { di, now, actS, k, c, n, jr, R, sk } = o, foot = skippedBits(sk);
  if (jr) return rideTile(jr, di, now, R, c && c !== jr && !rides(c) ? c : null) + (foot ? '<div class="nt2 only">' + foot + '</div>' : '');
  const my = s => { const t = noteOf(stopKey(s)).trim(); return t ? '<p class="mn">📝 ' + esc(t) + '</p>' : ''; };
  const head = (s, big) => '<button class="hd" ' + act(() => openStop(di, s)) + '><span class="e">' + emoOf(s) + '</span><span><b>' + esc(s.title) + '</b>' + (s.titleJa ? '<small lang="' + (s.titleLang || UI.lang) + '">' + rbh(s.titleJa, s.titleLang) + '</small>' : '') + '</span>' + icon('ChevronRight', 22) + '</button>' + (s.flightLeg ? '<p class="s">' + flightLine(s) + '</p>' : '');
  const lv = n ? goOff(n) : null, late = n && now >= lv && (n.travel || !c), up = moveUp(di, R), upB = up ? '<div class="b2">' + bt('', 'Go early: ' + esc(shortT(up.n)) + ' at ' + fmt(up.n.time), () => { set(up.q); flash('Moved up'); }) + '</div>' : '';
  const at = n && canHere(n) && !S.here[n.id];
  if (n && late) { // time to go, with no steps to show
    const eta = n.travel ? Math.max(hm(n.time), now + (now > lv + (n.travel.bufferMinutes || 0) ? Math.max(0, n.travel.minutes - (now - lv - (n.travel.bufferMinutes || 0))) : n.travel.minutes)) : hm(n.time), t = n.travel, hl = hoursLine(n, eta, null);
    return '<div class="nt2 go2"><p class="k">Time to go</p>' + head(n) + '<p class="s">' + (t ? dur(t.minutes) + ' ' + (MODE[t.mode] || ['', ''])[1] + ', there ' + about(eta, false) : 'Planned for ' + fmt(n.time)) + '</p>' + (n.warn ? '<p class="s">⚠️ ' + esc(n.warn) + '</p>' : '') + (hl ? '<p class="s">' + (hl.bad ? '⚠️ ' : '🕒 ') + esc(hl.txt) + '</p>' : '') + my(n)
      + (at ? bt('go', 'I’m here', () => setHere(n, di)) : '') + (t ? '<div class="b2">' + mapBtn(di, n) + (n.route ? bt('', 'Directions', () => set({ sheet: { kind: 'travel', di, id: n.id } })) : '') + '</div>' : '') + distBit(di, actS, k, at && n)
      + (c && !isDone(c) ? '<p class="un"><span>Still at ' + esc(shortT(c)) + '?</span>' + bt('', '+10 min', () => setLeft(c, di, 10)) + '</p>' : '') + lateBit(R) + undoBit(R, S.ed) + foot + '</div>';
  }
  if (c) {
    const here = S.here[c.id], ask = canHere(c) && !here, hl = hoursLine(c, now, now), fits = (c.extras || []).filter(x => n && x.mins <= lv - now), pv = actS[k - 2];
    const t = n ? (S.left[c.id] && !S.left[c.id].d ? S.left[c.id].at : lv) : null;
    return '<div class="nt2 at"><p class="k">' + (here ? 'Here since ' + fmt(here.at) : rides(c) ? 'On the way now' : 'Now') + '</p>' + head(c)
      + (t != null && t > now ? '<p class="s"><b>' + (rides(c) && !n.travel ? shortT(n) + ' at ' + fmt(n.time) : 'Leave at ' + fmt(t)) + '</b>, in ' + dur(t - now) + '</p>' : '')
      + (rides(c) ? rideLines(c, true, now, n ? hm(n.time) : null) : '') + (hl ? '<p class="s">' + (hl.bad ? '⚠️ ' : '🕒 ') + esc(hl.txt) + '</p>' : '') + (c.sq ? '<p class="s">↔ ' + dur(c.sq[1]) + ' instead of ' + dur(c.sq[0]) + '</p>' : '') + my(c)
      + (ask ? bt('go', 'I’m here', () => setHere(c, di)) + '<div class="b2">' + bt('', 'Done here', () => setLeft(c, di, null)) + mapBtn(di, c) + '</div>' : bt('go', rides(c) ? 'Arrived' : 'Done here', () => setLeft(c, di, null)))
      + (c.eat && c.eat.length ? '<div class="b2">' + bt('', '🍽️ ' + c.eat.length + (c.eat.length === 1 ? ' place to eat' : ' places to eat'), () => openStop(di, c)) + '</div>' : '') + (fits.length ? '<div class="b2">' + bt('', '⏳ ' + (fits.length === 1 ? esc(fits[0].title) : fits.length + ' things to do here'), () => openStop(di, c)) + '</div>' : '') + upB + distBit(di, actS, k, ask && c)
      + (pv && !S.left[pv.id] && !here && !S.left[c.id] && now - hm(c.time) < 45 ? '<p class="un"><span>Still ' + (rides(pv) ? 'on the way' : 'at ' + esc(shortT(pv))) + '?</span>' + bt('', '+10 min', () => setLeft(pv, di, 10)) + '</p>' : '')
      + (S.ed ? (n ? moreRow(rides(c) || c.type === 'flight' ? 'Delayed' : 'Stay longer', m => setLeft(c, di, m)) : '') + (canSkip(c) ? '<div class="ed1">' + bt('w', 'Skip this', () => skipNow(c)) + '</div>' : '') : '') + lateBit(R) + undoBit(R, false, c) + foot + '</div>';
  }
  if (!n) return '<div class="nt2 gap"><p class="k">That’s everything for today</p><p class="big m">Rest up</p>' + undoBit(R, S.ed) + foot + '</div>';
  const first = k === 0;
  return '<div class="nt2 ' + (first ? 'go2' : 'gap') + '"><p class="k">' + (first ? 'First, ' + esc(shortT(n)) + (n.travel ? '. Leave at ' : ' at ') + fmt(lv) : 'Free until ' + (n.travel ? 'you leave at ' : '') + fmt(lv)) + '</p><p class="big">' + (first ? 'In ' : '') + dur(lv - now) + '</p>' + (first ? my(n) : '')
    + (at && (!first || lv - now <= 20) ? '<div class="b2">' + bt('', 'I’m already at ' + esc(shortT(n)), () => setHere(n, di)) + '</div>' : '') + (n.travel ? '<div class="b2">' + mapBtn(di, n) + '</div>' : '') + upB + distBit(di, actS, k, null) + lateBit(R) + undoBit(R, false) + foot + '</div>';
}

/* ---------- the day ---------- */
function wxLine(day, isT, isPast, now) {
  if (isPast) return ''; const b = badWx(day), w = wxOf(day); if (!w) return ''; const old = isT && w.from != null && w.from * 60 + 60 <= now;
  return [b ? b.e + ' ' + (old ? b.txt.replace(/ (all day|from \d+(:\d+)? [ap]m)/, ' today') : b.txt) : (w.p >= 20 ? '🌦️ ' : '🌤️ ') + w.p + '% rain', w.lo != null ? w.lo + '° to ' + w.hi + '°' : ''].filter(Boolean).join(', ');
}
viewDay = function () {
  const C = clock(), todayIdx = C.todayIdx, now = C.now, selIdx = selDay(), day = days[selIdx], stops = stopsOf(selIdx), p = dp(day.date);
  const F = S.filter || '', isT = selIdx === todayIdx, isPast = todayIdx >= 0 ? selIdx < todayIdx : !C.before, R = adjust(selIdx), b = isPast ? null : badWx(day);
  if (isPast) S.ed = false;
  let h = strip2(selIdx, C) + '<div id="dayview" class="' + (S.slide === 'l' ? 'slide-l' : S.slide === 'r' ? 'slide-r' : '') + '">';
  const al = isPast ? [] : alertsOf(day).filter(a => !(isT && hm(a.time) < now)), wl = wxLine(day, isT, isPast, now);
  h += '<div class="dh2"><div><h1>' + esc(titleOf(day)) + '</h1>' + (isT ? '' : '<p>' + p.long + ', day ' + (selIdx + 1) + '</p>') + (wl ? '<p>' + esc(wl) + '</p>' : '') + (wetOn(day) ? '<p><b>☔ ' + esc(day.wet.label || 'Wet-weather plan') + ' is on</b></p>' : '') + al.map(a => '<p>' + (a.type === 'alarm' ? '⏰ ' : /taxi/i.test(a.label) ? '🚕 ' : '🚉 ') + esc(a.label) + ' ' + fmt(a.time) + '</p>').join('') + (b && day.wet && !wetOn(day) ? bt('wp', '☔ Use the wet plan', () => flipWet(day)) : '') + '</div>'
    + bt('fb' + (S.fl || F ? ' on' : ''), '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.500"/><path d="M16 16l4.500 4.500"/></svg>', () => { S.fl = !(S.fl || F); set({ filter: '' }); }, S.fl || F ? 'Close search and filters' : 'Search and filter') + (isT || isPast ? '' : pencil()) + '</div>';
  if (S.fl || F) h += '<div class="fchips" role="group" aria-label="Show">' + [['', 'All'], ['travel', 'Travel'], ['food', 'Food'], ['booked', 'Booked']].map(f => '<button class="fchip' + (F === f[0] ? ' on' : '') + '" aria-pressed="' + (F === f[0]) + '" ' + act(() => set({ filter: F === f[0] ? '' : f[0] })) + '>' + f[1] + '</button>').join('') + bt('fchip find', 'Search', openFind) + '</div>';
  if (F && !stops.some(s => !S.skip[s.id] && fKeep(F, s))) h += '<p class="fnone">' + ({ travel: 'No trains or flights on this day', food: 'No meals planned on this day', booked: 'Nothing booked on this day' })[F] + '</p>';
  if (day.choice && !day.choice.at && !choiceSel(day)) h += '<div class="choice"><span class="q">' + esc(day.choice.prompt) + '</span><div class="opts">' + day.choice.options.map(o => '<button class="opt" ' + act(() => set({ choice: Object.assign({}, S.choice, { [day.date]: o.key }) })) + '><span class="e">' + o.emoji + '</span><span class="l">' + esc(o.label) + '</span><span lang="' + UI.lang + '">' + esc(o.labelJa) + '</span><span class="s">' + esc(o.summary) + '</span><span class="s"><b>' + esc(o.travel) + '</b></span></button>').join('') + '</div></div>';

  const SK = id => !!S.skip[id], actS = stops.filter(s => !SK(s.id)), k = isT ? actS.filter(s => hm(s.time) <= now).length : isPast ? actS.length : 0;
  const fin = isT && k > 0 && isDone(actS[k - 1]), gone = isPast ? actS.length : fin ? k : Math.max(0, k - 1), c = isT && k > 0 && !fin ? actS[k - 1] : null, n = isT ? actS[k] : null;
  const from = gone > 0 ? stops.indexOf(actS[gone - 1]) + 1 : 0, nIdx = n ? stops.indexOf(n) : stops.length; // what's skipped after the last thing you did stays in sight
  const hasLv = s => { const ia = actS.indexOf(s), pr = actS[ia - 1], pw = stops[stops.indexOf(s) - 1]; return !!(s.travel && !s.inPark && pr && !TRANSIT[pr.type] && !(pw && TRANSIT[pw.type] && !SK(pw.id))); };
  const jr = !isT ? null : actS.find((s, ia) => { if (isDone(s) || !splits(s) || actS.slice(ia + 1).some(x => S.left[x.id] || S.here[x.id] || prog(x))) return false; const cur = ia === k - 1, nx = ia === k; return rides(s) ? (cur && !fin) || !!prog(s) || (nx && now >= hm(s.time) - 20) : hasLv(s) && !S.here[s.id] && (!!prog(s) || ((nx || cur) && now >= goOff(s) - 20 && now < hm(s.time) + 45)); }) || null;

  const pastRow = s => '<button class="pr2' + (SK(s.id) ? ' sk' : '') + '"' + dn(stopKey(s)) + ' ' + act(() => openStop(selIdx, s)) + '><span class="t">' + fmt(s.time) + '</span><span aria-hidden="true">' + emoOf(s) + '</span><span>' + nm(stopKey(s)) + esc(s.title) + (SK(s.id) ? ' <small>' + (S.again[s.id] ? 'moved to ' + shortDay(S.again[s.id]) : 'skipped') + '</small>' : '') + '</span></button>';
  if (isPast) h += '<div class="pl2">' + stops.map(pastRow).join('') + '</div>';
  if (isT && from > 0) h += '<button class="er2" aria-expanded="' + S.expandPast + '" ' + act(() => set({ expandPast: !S.expandPast })) + '><span><b>Earlier today</b>, ' + gone + ' done<span class="em" aria-hidden="true">' + stops.slice(0, from).map(s => '<i' + (SK(s.id) ? ' class="sk"' : '') + '>' + emoOf(s) + '</i>').join('') + '</span></span>' + icon(S.expandPast ? 'ChevronUp' : 'ChevronDown', 22, 2.4) + '</button>' + (S.expandPast ? '<div class="pl2">' + stops.slice(0, from).map(pastRow).join('') + '</div>' : '');
  h += tixBad(selIdx);
  if (isT) {
    h += '<div class="nl2"><span class="nt">' + fmt(now) + '</span><i></i>' + pencil() + '</div>';
    const lb = lateBox(selIdx, isT, now), w = [lb.indexOf('<div class="lb bad"'), lb.indexOf('<div class="lb ask"')].filter(x => x >= 0); if (w.length) h += lb.slice(Math.min(...w)); // only what needs an answer; the rest is in the tile
    if (actS.length) h += nowTile({ di: selIdx, now, actS, k, c, n, jr, R, sk: stops.slice(from, nIdx).filter(s => SK(s.id)) });
  }

  if (!isPast) {
    let split = !!(day.choice && day.choice.at), inSec = false, slot = null, last = null;
    const sws = S.ed ? new Set(actS.filter(s => swapList(selIdx, s.id).length).map(s => s.id)) : null;
    h += '<div class="secs">';
    stops.forEach((s, i) => {
      if (i < from) return;
      const dc = split && optKey(day, s.id) ? ((split = false), !SK(s.id) || S.choice[day.date] ? decideCard(selIdx, s, isT, now, isPast) : '') : '';
      if (isT && ((SK(s.id) && i < nIdx) || s === c || (s === jr && rides(s)))) { h += dc; return; }
      if (s.slot !== slot) { slot = s.slot; if (inSec) h += '</div>'; h += '<div class="psec sl-' + (slot || 'morning') + (last ? ' from-' + last : '') + '"><span class="wm" aria-hidden="true">' + ({ morning: '🌅', noon: '☀️', evening: '🌙' }[slot] || '') + '</span>'; last = slot || 'morning'; inSec = true; }
      h += dc;
      if (SK(s.id)) { const nx = stops.slice(i + 1).find(x => !SK(x.id)), a = goOff(s), z = nx ? goOff(nx) : null; h += '<div class="sk3">' + skippedBits([s]) + (z == null ? '' : z - a >= 10 ? '<p>Free ' + fmt(a) + ' to ' + fmt(z) + '</p>' : '') + '</div>'; return; }
      const ia = actS.indexOf(s), e = entityOf(s), isN = s === n, keep = !F || fKeep(F, s) || isN, t = s.travel;
      if (!keep) { h += '<button class="thin" data-s="' + esc(s.id) + '" ' + act(() => openStop(selIdx, s)) + '><span class="tm">' + fmt(s.time) + '</span><span class="em">' + emoOf(s) + '</span><span class="tt">' + esc(s.title) + '</span></button>'; return; }
      if (hasLv(s) && s !== jr && !(isN && now >= goOff(s))) { const m = MODE[t.mode] || ['➡️', ''], ls = lineSummary(s.route), l = goOff(s), f0 = rides(s) && (s.route || [])[0], veh = f0 && !f0.line && (f0.mode === 'taxi' || f0.mode === 'bus') ? f0 : null; /* a taxi or bus to the train comes first, not the walk to its stop */ h += '<button class="lv2"' + dn(goKey(s)) + ' ' + act(() => set({ sheet: { kind: 'travel', di: selIdx, id: s.id } })) + '><span class="e" aria-hidden="true">' + (veh ? MODE[veh.mode][0] : m[0]) + '</span><span><b>' + nm(goKey(s)) + 'Leave ' + (s.planLeave != null && s.planLeave !== l ? '<s>' + fmt(s.planLeave) + '</s> ' : '') + fmt(l) + '</b><small>' + (veh ? esc(brief(veh.text)) + (ls ? ', then ' + esc(ls) : '') + '</small><small>' : '') + dur(t.minutes) + ' ' + m[1] + (veh ? ' to the ' + veh.mode : '') + (t.guess ? ', a guess' : '') + (ls && !veh ? (rides(s) && t.mode === 'walk' ? ', then ' : ', ') + esc(ls) : '') + '</small>' + (s.warn ? '<small class="bad">⚠️ ' + esc(s.warn) + '</small>' : '') + '</span></button>' + (F === 'travel' && s.route && !rides(s) ? legsHtml(s.route) : ''); }
      const eta = isN && t && !s.inPark ? Math.max(hm(s.time), now + t.minutes) : hm(s.time), hl = hoursLine(s, eta, null), ch = S.again[s.id] ? null : chances(s)[0], ahead = e.status === 'tbd', sm = x => '<small>' + x + '</small>';
      h += '<div class="st2' + (ahead ? ' ahead' : '') + '"><button data-s="' + esc(s.id) + '"' + dn(stopKey(s)) + ' ' + act(() => openStop(selIdx, s)) + '><span class="e" aria-hidden="true">' + emoOf(s) + '</span><span><span class="tm">' + (s.plan ? '<s>' + fmt(s.plan) + '</s> ' : '') + fmt(s.time) + (ahead ? '<i class="pill ahead">Book ahead</i>' : e.status === 'booked' ? '<i class="pill booked">Booked</i>' : e.status === 'optional' ? '<i class="pill opt">Optional</i>' : '') + (s.timed ? '<i class="pill timed">' + clockFace(s.timed) + ' ' + esc(t12(s.timed)) + '</i>' : '') + '</span>'
        + '<b>' + nm(stopKey(s)) + esc(s.title) + '</b>' + (s.titleJa ? '<small lang="' + (s.titleLang || UI.lang) + '">' + rbh(s.titleJa, s.titleLang) + '</small>' : '')
        + (s.type === 'hotel' && e.codes ? sm(e.codes.map(x => x[2] + ' <b>' + esc(x[1]) + '</b>').join(' ')) : '') + (rides(s) ? rideLines(s, isT, now, arrivesThen(s) ? hm(s.time) : actS[ia + 1] ? hm(actS[ia + 1].time) : null) : '') + (s.flightLeg ? sm(flightLine(s)) : '')
        + (s.sq ? sm('↔ ' + dur(s.sq[1]) + ' instead of ' + dur(s.sq[0])) : '') + (hl ? '<small' + (hl.bad ? ' class="bad">⚠️ ' : '>🕒 ') + esc(hl.txt) + '</small>' : '') + (ch && !F ? sm('↻ If you miss it: ' + shortDay(ch.date) + ', ' + wall(ch.time)) : '') + (s.eat && s.eat.length ? sm('🍽️ ' + (F === 'food' ? s.eat.map(x => esc(x.name)).join(', ') : s.eat.length + (s.eat.length === 1 ? ' place to eat' : ' places to eat'))) : '')
        + (s.about && !F && (!isT || isN) ? '<small class="ab">' + esc(s.about) + '</small>' : '') + '</span></button>'
        + (S.ed && (canSkip(s) || sws.has(s.id)) ? '<div class="ed2">' + (sws.has(s.id) ? bt('', '⇅ Swap', () => set({ sheet: { kind: 'swap', di: selIdx, id: s.id } }), 'Swap ' + s.title) : '') + (canSkip(s) ? bt('', 'Skip this', () => skipNow(s), 'Skip ' + s.title) : '') + '</div>' : '') + '</div>' + (F === 'travel' && rides(s) && s.route ? legsHtml(s.route.slice(firstLine(s.route))) : '');
    });
    h += (inSec ? '</div>' : '') + '</div>';
    if (S.ed) h += changesBox(selIdx, R);
  }
  const nd = days[selIdx + 1], nt = day.night || {};
  if (nt.kind === 'flight' || !nd) h += D.flights.length ? '<div class="ngt">' + bt('g', '✈️ ' + esc(nt.label || 'Your flights'), () => { set({ tab: 'flights' }); window.scrollTo(0, 0); }) + '</div>' : '';
  else { const a = isPast ? null : alertsOf(nd).find(x => x.type === 'alarm'), l = isPast ? null : alertsOf(nd).find(x => x.type !== 'alarm');
    h += '<div class="ngt"><button class="g" ' + act(() => goDay(selIdx + 1, 'l')) + '>' + (isT ? 'Tomorrow' : 'Next day') + (a ? ', get up at<b>' + fmt(a.time) + '</b>' : '<b class="t">' + esc(titleOf(nd)) + '</b>') + (l ? '<small>' + esc(l.label) + ' at ' + fmt(l.time) + '</small>' : '') + '</button>' + (NATIVE && isT && a ? bt('a', 'Set alarm', () => { nat('setAlarm', hm(a.time), (nd.title || 'Trip') + ': ' + (a.label || 'Get up')); flash('Alarm set for ' + fmt(a.time)); }) : '') + '</div>'; }
  S.slide = '';
  return h + wxFoot(day) + '</div>';
};

/* ---------- Trip tab: everything that isn't about one day ---------- */
function viewTrip() {
  const C = clock(), end = dp(D.trip.end || days[days.length - 1].date), row = (t, fn) => bt('fr', '<span>' + t + '</span>' + icon('ChevronRight', 22, 2.4), fn);
  let h = '<header class="trip wave' + ([...(UI.hero || '')].length > 3 ? ' long' : '') + '"><div class="kanji">' + esc(UI.hero || '') + '</div><div><div class="name">' + esc(D.trip.name) + ' trip</div><div class="meta">' + (C.todayIdx >= 0 ? 'Day ' + (C.todayIdx + 1) + ' of ' + days.length + ', until ' + end.long : dp(D.trip.start).long + ' to ' + end.long) + '</div></div></header>';
  if (SOS.length || S.contacts.length) h += bt('sos2', '<b>SOS</b><span>Emergency numbers<small>Police, ambulance, embassy, friends</small></span>', openSos);
  h += '<h2 class="th2">All the days</h2><div class="dl2">' + PLACES.map(g => (PLACES.length > 1 ? '<h3>' + esc(g.n) + '</h3>' : '') + g.d.map(i => { const d = days[i], q = dp(d.date); return '<button class="' + (i === C.todayIdx ? 'today' : (C.todayIdx >= 0 ? i < C.todayIdx : !C.before) ? 'past' : '') + '" ' + act(() => { S.tab = 'day'; S.dayIdx = -1; goDay(i); persist(); }) + '><b>' + q.wk + ' ' + q.d + '</b><span aria-hidden="true">' + (d.emoji || '') + '</span><span>' + esc(titleOf(d)) + '</span></button>'; }).join('')).join('') + '</div>';
  h += '<div class="tb2">' + bt('d', 'Play the story', openStory) + '<div>Text size ' + aaBtn() + '</div></div>';
  h += '<h2 class="th2">Trip file</h2><div class="fl2">' + row('Open a trip or an update', pickFile) + '<a class="fr" href="#export"><span>Share or export</span>' + icon('ChevronRight', 22, 2.4) + '</a>' + row('Preview another day and time', () => simSet(days[0].date, 6 * 60)) + (NATIVE ? row('Test the reminders (' + (nat('reminderCount') || 0) + ' set)', () => nat('testReminder')) : row('Back to the start screen', () => { try { localStorage.removeItem('trip-data'); } catch (e) {} location.reload(); })) + '</div>';
  return h + '<div style="height:20px"></div>';
}
{ const old = viewPacking; viewPacking = function () { return old().split('<div style="padding:20px;text-align:center"><a href="#export"')[0] + '<div style="height:20px"></div>'; }; }
{ const oldB = viewBookings, oldF = viewFlights, seg = () => D.flights.length ? '<div class="seg2">' + [['bookings', 'Everything booked'], ['flights', 'Flight times']].map(x => '<button class="' + (S.tab === x[0] ? 'on' : '') + '" aria-pressed="' + (S.tab === x[0]) + '" ' + act(() => { set({ tab: x[0] }); window.scrollTo(0, 0); }) + '>' + x[1] + '</button>').join('') + '</div>' : '';
  const put = (h, s) => { const i = h.indexOf('<p class="psub">'); return i < 0 ? s + h : h.slice(0, i) + s + h.slice(i); };
  viewBookings = function () { return put(oldB().replace(/<div style="padding:12px 16px 0"><button class="bigbtn sec"[^]*?<\/button><\/div>/, ''), seg()); };
  viewFlights = function () { return oldF().replace('<div class="fl-h">', () => seg() + '<div class="fl-h">'); }; }

ICON.MapPin = '<path d="M12 21s7-6.200 7-11.500a7 7 0 0 0-14 0C5 14.800 12 21 12 21z"/><circle cx="12" cy="9.500" r="2.500"/>';
const TABS2 = [['day', 'Day', 'CalendarDays'], ['bookings', 'Bookings', 'Ticket'], ['food', 'Food', 'UtensilsCrossed'], ['packing', 'Pack', 'Luggage'], ['trip', 'Trip', 'MapPin']].filter(t => t[0] !== 'food' || Object.keys(FOOD).length);
render = function () {
  ACTS = []; const el = document.getElementById('app'), root = document.documentElement;
  root.classList.toggle('hc', S.sz === 2); root.classList.toggle('sm', S.sz === 0); el.classList.toggle('wide', S.tab === 'day'); el.classList.toggle('sim', !!SIM);
  const v = ({ bookings: viewBookings, flights: viewFlights, food: viewFood, packing: viewPacking, trip: viewTrip }[S.tab] || viewDay)(), cur = S.tab === 'flights' ? 'bookings' : S.tab;
  el.innerHTML = v + simBar() + '<div class="tabs"><nav aria-label="Sections" style="grid-template-columns:repeat(' + TABS2.length + ',1fr)">' + TABS2.map(t => '<button class="' + (cur === t[0] ? 'on' : '') + '" aria-current="' + (cur === t[0] ? 'page' : 'false') + '" ' + act(() => { if (t[0] === 'day' && S.tab === 'day') S.dayIdx = null; S.ed = false; set({ tab: t[0], sheet: null }); window.scrollTo(0, 0); }) + '>' + icon(t[2], 27, 2.4) + '<span>' + t[1] + '</span></button>').join('') + '</nav></div>';
  placeStrip(); renderLayer();
  document.body.style.overflow = (S.sheet || S.show || S.story || S.exp || S.sos || S.find) ? 'hidden' : '';
};
