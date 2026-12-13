#!/usr/bin/env python3
"""Refuse to commit anything personal.

Reads your private trip files (default: trips/*.json and private/*.json, which git ignores),
collects the values that identify you (booking refs, codes, phone numbers, names, addresses,
e-mail search terms, guest names) and checks that none of them appear in files git would commit.

  python3 tools/privacy_check.py                 # check what's staged/tracked
  python3 tools/privacy_check.py --trips path/to/trip.json

Install as a git hook so it runs on every commit:
  cp tools/pre-commit .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
"""
import argparse, glob, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYS = {'ref', 'code', 'codes', 'phone', 'p', 'address', 'guestLine', 'travellers', 'contacts', 'name', 'footer', 'notes', 'steps', 'url'}
GENERIC = {'110', '119', '120', '112', '118'}   # public emergency numbers are fine


def secrets_from(o, out, key=None):
    if isinstance(o, dict):
        for k, v in o.items(): secrets_from(v, out, k)
    elif isinstance(o, list):
        for x in o: secrets_from(x, out, key)
    elif isinstance(o, (str, int)) and key in KEYS:
        s = str(o).strip()
        for piece in re.split(r'[,\n]', s) if key in ('notes', 'steps', 'footer') else [s]:
            piece = piece.strip()
            # keep distinctive values only: refs, codes, phone numbers, longer names/addresses
            if piece in GENERIC or len(piece) < 4: continue
            if re.search(r'\d{3,}', piece) or (key in ('name', 'travellers', 'guestLine', 'address', 'p', 'phone') and len(piece) >= 6):
                out.add(piece)
    elif isinstance(o, str):
        # any long digit run (booking numbers, phone numbers) anywhere in a private trip
        for m in re.findall(r'[A-Z0-9][A-Z0-9.\-]{6,}', o):
            if re.search(r'\d{4,}', m): out.add(m)


def tracked_files():
    try:
        files = subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard'], cwd=ROOT,
                               capture_output=True, text=True, check=True).stdout.split('\n')
    except Exception:
        files = [os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, '**', '*'), recursive=True)]
    return [f for f in files if f and os.path.isfile(os.path.join(ROOT, f))]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--trips', nargs='*')
    a = ap.parse_args()
    paths = a.trips or [p for p in glob.glob(os.path.join(ROOT, 'trips', '*.json')) + glob.glob(os.path.join(ROOT, 'private', '*.json'))
                        if 'sample-trip' not in os.path.basename(p)]
    if not paths:
        print('privacy check: no private trip files found to compare against (that is fine).'); return
    secrets = set()
    for p in paths:
        try: secrets_from(json.load(open(p, encoding='utf-8')), secrets)
        except Exception as e: print('skipping', p, e)
    bad = []
    for f in tracked_files():
        if f.startswith('trips/') and 'sample-trip' not in f: bad.append((f, '(private trip file is tracked!)')); continue
        try: text = open(os.path.join(ROOT, f), encoding='utf-8', errors='ignore').read()
        except Exception: continue
        for s in secrets:
            if s in text: bad.append((f, s[:40]))
    if bad:
        print('✋ Personal data found in files that would be committed:')
        for f, s in bad[:50]: print('   %s  ←  %s' % (f, s))
        sys.exit(1)
    print('privacy check: OK (%d private values checked across %d files)' % (len(secrets), len(tracked_files())))


if __name__ == '__main__':
    main()
