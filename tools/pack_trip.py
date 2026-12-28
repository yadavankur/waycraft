#!/usr/bin/env python3
"""Pack a trip: add the reading aids (romaji/hiragana for Japanese, pinyin for Chinese) that the
app shows above names, then validate.  Phones can't do this conversion offline, so it is
precomputed here and stored inside the trip file under "readings".

  pip install -r tools/requirements.txt
  python3 tools/pack_trip.py trips/my-trip.json            # writes trips/my-trip.packed.json
  python3 tools/pack_trip.py trips/my-trip.json -o out.json

Trip-specific pronunciations go in the trip file itself:
  "readingOverrides": { "ja": { "箕面": "minoo" }, "hira": { "宝塚": "たからづか" } }
Scripts without kanji/hanzi (Vietnamese, Thai, …) need no readings; the tool just validates.
"""
import argparse, json, os, re, sys

JA_RE = re.compile(r'[぀-ヿ一-鿿]')      # kana or kanji
KANA_RE = re.compile(r'[぀-ヿ]')
HAN_RE = re.compile(r'[一-鿿]')
KANJI = re.compile(r'[一-鿿々]')
HKEY = re.compile(r'^[一-鿿々0-9ノヶ]+$')
PART = {'は': 'wa', 'を': 'o', 'へ': 'e'}
NAME_KEYS = ('titleJa', 'labelJa', 'lineJa', 'towardJa', 'frmJa', 'toJa', 'ja', 'place')
SKIP_KEYS = ('readings', 'readingOverrides')


def walk_strings(o, out, skip_zh=True):
    if isinstance(o, str):
        out.append(o)
    elif isinstance(o, list):
        for x in o: walk_strings(x, out, skip_zh)
    elif isinstance(o, dict):
        for k, v in o.items():
            if k in SKIP_KEYS: continue
            walk_strings(v, out, skip_zh)


def is_zh_ctx(o):
    return isinstance(o, dict) and str(o.get('lang') or o.get('titleLang') or '').startswith('zh')


def split_langs(trip):
    """Collect Japanese and Chinese strings. Chinese comes from food.zh, zh-tagged SOS countries and zh-titled stops."""
    ja, zh = set(), set()
    def visit(o, zh_ctx=False):
        if isinstance(o, str):
            if HAN_RE.search(o) or KANA_RE.search(o):
                (zh if zh_ctx and not KANA_RE.search(o) else ja).add(o)
        elif isinstance(o, list):
            for x in o: visit(x, zh_ctx)
        elif isinstance(o, dict):
            here = zh_ctx or is_zh_ctx(o)
            for k, v in o.items():
                if k in SKIP_KEYS: continue
                if k == 'titleJa' and str(o.get('titleLang', '')).startswith('zh'): visit(v, True)
                else: visit(v, here)
    food = trip.get('food') or {}
    for k, v in food.items():
        visit(v, str(v.get('lang', k)).startswith('zh'))
    rest = {k: v for k, v in trip.items() if k != 'food'}
    visit(rest)
    return ja, zh


def readings(trip):
    ov = trip.get('readingOverrides') or {}
    OVR = dict(ov.get('ja') or {})
    ja, zh = split_langs(trip)
    out = {'ja': {}, 'zh': {}, 'sja': {}, 'szh': {}, 'hja': {}, 'hd': {}}
    if ja:
        import pykakasi, jaconv
        kks = pykakasi.kakasi()
        keys = sorted(OVR, key=len, reverse=True)

        def seg_ja(t):
            res, i, buf = [], 0, ''
            def flush():
                nonlocal buf
                if buf:
                    for x in kks.convert(buf):
                        o = x['orig']; r = PART.get(o, x['hepburn'])
                        res.append([o, r if JA_RE.search(o) else None])
                    buf = ''
            while i < len(t):
                m = next((k for k in keys if t.startswith(k, i)), None)
                if m: flush(); res.append([m, OVR[m]]); i += len(m)
                else: buf += t[i]; i += 1
            flush()
            hira = re.compile(r'^[぀-ゟ]+$'); fixed = []
            for s_, r_ in res:   # split a particle pykakasi glued onto the next word
                if r_ and len(s_) > 1 and s_[0] in 'はをへ' and hira.match(s_) and fixed and fixed[-1][1] and not hira.match(fixed[-1][0]):
                    fixed.append([s_[0], PART[s_[0]]]); rest = s_[1:]
                    fixed.append([rest, ''.join(x['hepburn'] for x in kks.convert(rest))])
                else: fixed.append([s_, r_])
            merged = []
            for s_, r_ in fixed:
                if r_ is None and merged and merged[-1][1] is None: merged[-1][0] += s_
                else: merged.append([s_, r_])
            return merged

        out['sja'] = {t: seg_ja(t) for t in sorted(ja)}
        for sg in out['sja'].values():
            for s_, r_ in sg:
                if r_ and s_ not in out['ja']: out['ja'][s_] = r_
        out['ja'].update(OVR)

        HOVR = {k: ''.join(jaconv.alphabet2kana(w) for w in v.split()) for k, v in OVR.items() if HKEY.match(k)}
        HOVR.update(ov.get('hira') or {})
        hkeys = sorted(HOVR, key=len, reverse=True)

        def seg_hira(t):
            res, i, buf = [], 0, ''
            def flush():
                nonlocal buf
                if buf:
                    for x in kks.convert(buf): res.append([x['orig'], x['hira']])
                    buf = ''
            while i < len(t):
                m = next((k for k in hkeys if t.startswith(k, i)), None)
                if m: flush(); res.append([m, HOVR[m]]); i += len(m)
                else: buf += t[i]; i += 1
            flush()
            outp = []
            for s_, h in res:
                if not KANJI.search(s_):
                    if outp and outp[-1][1] is None: outp[-1][0] += s_
                    else: outp.append([s_, None])
                    continue
                tail = head = ''
                while len(s_) > 1 and h and s_[-1] == h[-1] and not KANJI.match(s_[-1]): tail = s_[-1] + tail; s_ = s_[:-1]; h = h[:-1]
                while len(s_) > 1 and h and s_[0] == h[0] and not KANJI.match(s_[0]): head += s_[0]; s_ = s_[1:]; h = h[1:]
                if head: outp.append([head, None])
                outp.append([s_, h])
                if tail: outp.append([tail, None])
            return outp

        names = set()
        def walk_names(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k in SKIP_KEYS: continue
                    if k in NAME_KEYS and isinstance(v, str) and JA_RE.search(v) and not str(o.get('titleLang', '')).startswith('zh'): names.add(v)
                    else: walk_names(v)
            elif isinstance(o, list):
                for x in o: walk_names(x)
        walk_names({k: v for k, v in trip.items() if k != 'food'})
        out['hja'] = {t: seg_hira(t) for t in sorted(names)}
        for sg in out['hja'].values():
            for s_, h in sg:
                if h and s_ not in out['hd']: out['hd'][s_] = h
        out['hd'].update(HOVR)
    if zh:
        from pypinyin import pinyin, Style
        def seg_zh(t):
            res = []
            for ch, p in zip(t, pinyin(t, style=Style.TONE, errors=lambda x: [None] * len(x))):
                p = p[0] if p else None
                if p is None or not HAN_RE.match(ch):
                    if res and res[-1][1] is None: res[-1][0] += ch
                    else: res.append([ch, None])
                else: res.append([ch, p])
            return res
        out['szh'] = {t: seg_zh(t) for t in sorted(zh)}
        for sg in out['szh'].values():
            for s_, r_ in sg:
                if r_ and s_ not in out['zh']: out['zh'][s_] = r_
    return out


def validate(trip):
    errs = []
    if not isinstance(trip.get('trip'), dict): errs.append('missing "trip" object')
    days = trip.get('days')
    if not isinstance(days, list) or not days: errs.append('missing "days" list')
    ids = set()
    for d in days or []:
        if not re.match(r'^\d{4}-\d{2}-\d{2}$', str(d.get('date', ''))): errs.append('day with bad date: %r' % d.get('date'))
        stops = list(d.get('stops') or [])
        for o in (d.get('choice') or {}).get('options', []): stops += o.get('stops', [])
        stops += (d.get('wet') or {}).get('stops', [])
        for s in stops:
            if s.get('id') in ids: errs.append('duplicate stop id %s' % s.get('id'))
            ids.add(s.get('id'))
            if not re.match(r'^\d{1,2}:\d{2}$', str(s.get('time', ''))): errs.append('stop %s has bad time %r' % (s.get('id'), s.get('time')))
    for k in ('flights', 'stays', 'bookings'):
        if not isinstance(trip.get(k, []), list): errs.append('"%s" must be a list' % k)
    return errs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('trip'); ap.add_argument('-o', '--out')
    a = ap.parse_args()
    trip = json.load(open(a.trip, encoding='utf-8'))
    errs = validate(trip)
    if errs:
        print('Problems found:\n  ' + '\n  '.join(errs)); sys.exit(1)
    trip['readings'] = readings(trip)
    out = a.out or re.sub(r'(\.packed)?\.json$', '', a.trip) + '.packed.json'
    json.dump(trip, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    r = trip['readings']
    print('packed %s -> %s  (%d days, %d ja phrases, %d names, %d zh phrases, %.0f KB)' % (
        a.trip, out, len(trip['days']), len(r['sja']), len(r['hja']), len(r['szh']), os.path.getsize(out) / 1024))


if __name__ == '__main__':
    main()
