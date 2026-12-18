"""Generates the "Build with A·I" mark, badge and banner (SVG). Run: python3 brand/make_brand.py"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
BLUE, CORAL, NAVY, WHITE = '#4FC3F7', '#FF8A80', '#0F2242', '#FFFFFF'
FONT = "font-family=\"'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif\""

def mark(x=0, y=0, size=200, letters=True):
    """The split mark: circuit 'A' (automation) | brain 'I' (the human). Drawn in a 200x200 box."""
    s = size / 200
    circuit = ''.join(f'<path d="{d}"/>' for d in [
        'M92 22 V178', 'M92 36 H74 L62 24', 'M92 58 H60', 'M92 88 H80', 'M92 100 H76', 'M92 112 H80',
        'M92 142 H72 L60 154', 'M92 166 H80 L70 176'])
    nodes = ''.join(f'<circle cx="{cx}" cy="{cy}" r="7"/>' for cx, cy in [(56, 18), (52, 58), (55, 159), (65, 181)])
    brain = ('<path d="M104 24 C116 12 138 12 146 26 C162 22 174 36 172 52 C186 60 188 82 178 92 '
             'C190 104 188 126 174 132 C180 150 168 166 150 164 C144 180 120 186 104 176 Z"/>'
             '<path d="M128 34 C138 38 140 48 134 54"/><path d="M174 66 C164 66 160 74 162 82"/>'
             '<path d="M118 152 C126 146 138 148 142 156"/><path d="M176 112 C168 112 164 120 166 128"/>')
    txt = ''
    if letters:
        txt = (f'<text x="50" y="126" {FONT} font-weight="800" font-size="74" fill="{WHITE}" text-anchor="middle">A</text>'
               f'<text x="141" y="126" {FONT} font-weight="800" font-style="italic" font-size="74" fill="{WHITE}" text-anchor="middle">I</text>')
    return (f'<g transform="translate({x} {y}) scale({s})">'
            f'<g fill="none" stroke="{BLUE}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round">{circuit}</g>'
            f'<g fill="{NAVY}" stroke="{BLUE}" stroke-width="6">{nodes}</g>'
            f'<g fill="none" stroke="{CORAL}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round">{brain}</g>'
            f'{txt}</g>')

def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{title}">'
            f'<title>{title}</title>{body}</svg>\n')

def tagline(x, y, size, anchor='start'):
    """'Automate what I decide' with the A in blue and the I in coral."""
    return (f'<text x="{x}" y="{y}" {FONT} font-size="{size}" fill="{WHITE}" text-anchor="{anchor}">'
            f'<tspan fill="{BLUE}" font-weight="800">A</tspan>utomate what <tspan fill="{CORAL}" font-weight="800" font-style="italic">I</tspan> decide</text>')

def mark_svg():
    """Just the mark, on navy, for inlining in pages."""
    return svg(200, 200, f'<rect width="200" height="200" rx="40" fill="{NAVY}"/>' + mark(), 'A·I').replace(' width="200" height="200" role', ' role')


def files():
    out = {}
    out['mark.svg'] = svg(200, 200, f'<rect width="200" height="200" rx="40" fill="{NAVY}"/>' + mark(), 'A·I')
    out['banner.svg'] = svg(1200, 420,
        f'<rect width="1200" height="420" fill="{NAVY}"/>'
        f'<text x="90" y="200" {FONT} font-weight="800" font-size="104" fill="{WHITE}">Build with</text>'
        + tagline(94, 280, 46) + mark(780, 40, 340), 'Build with A·I — Automate what I decide')
    # README badge: small, no tagline (unreadable at this size)
    out['badge.svg'] = svg(176, 36,
        f'<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="{BLUE}"/><stop offset="1" stop-color="{CORAL}"/></linearGradient></defs>'
        f'<rect x="1" y="1" width="174" height="34" rx="17" fill="{NAVY}" stroke="url(#g)" stroke-width="2"/>'
        f'<text x="18" y="23.5" {FONT} font-weight="700" font-size="16" fill="{WHITE}">Build with</text>' + mark(118, 2, 32), 'Build with A·I')
    return out

if __name__ == '__main__':
    for name, text in files().items():
        open(os.path.join(HERE, name), 'w', encoding='utf-8').write(text)
        print('wrote brand/' + name)
