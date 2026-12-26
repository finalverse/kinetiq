"""Draw the KINETIQ identity. Run from the repository root with Python 3.12."""
from pathlib import Path
from math import sin, cos, pi

OUT = Path("assets/brand")
INK, PAPER, FLARE = "#101418", "#F7F5EF", "#FF7048"


def symbol(fill):
    return f'''<g fill="{fill}">
<circle cx="31" cy="19" r="12"/>
<path d="M9 40H30L23 72Q20 85 6 90Z"/>
<path d="M30 87L37 53Q40 39 51 32L84 10L94 25L58 49L85 87H61L45 62Q42 82 30 87Z"/>
</g>'''


def letters(fill):
    return f'''<path stroke="{fill}" stroke-width="10" fill="none" d="M5 0V54M40 1L7 31M20 19L42 52M59 0V54M81 54V3H83L117 51H119V0M179 5H141V49H179M141 26H174M190 5H236M213 5V54M253 0V54M325 27A24 23 0 1 1 277 27A24 23 0 1 1 325 27ZM305 32L329 56"/>'''


def save(name, width, height, art):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img"><title>Finalverse KINETIQ</title>\n{art}\n</svg>\n'
    (OUT / f"{name}.svg").write_text(svg)


def place(x, y, scale, content):
    return f'<g transform="translate({x} {y}) scale({scale})">{content}</g>'


def type_line(x, y, size, content, fill=PAPER, spacing=0):
    return f'<text x="{x}" y="{y}" font-family="Helvetica Neue,Arial,sans-serif" font-size="{size}" fill="{fill}" letter-spacing="{spacing}">{content}</text>'


OUT.mkdir(parents=True, exist_ok=True)
save("symbol", 100, 100, symbol(FLARE))
save("wordmark-horizontal", 350, 82, place(9, 12, 1, letters(INK)))
save("wordmark-vertical", 360, 242, place(104, 1, 1.52, symbol(FLARE)) + place(14, 168, 1, letters(INK)))
for name, fg, accent, bg in (("primary", INK, FLARE, None), ("light", INK, FLARE, PAPER),
                             ("dark", PAPER, FLARE, INK), ("mono", INK, INK, None)):
    base = f'<rect width="480" height="128" fill="{bg}"/>' if bg else ""
    save(name, 480, 128, base + place(10, 15, 1, symbol(accent)) + place(125, 37, 1, letters(fg)))
for name, radius, fg, bg in (("app-icon", 23, FLARE, INK), ("avatar", 0, INK, FLARE), ("favicon", 20, INK, FLARE)):
    save(name, 100, 100, f'<rect width="100" height="100" rx="{radius}" fill="{bg}"/>' + place(9,9,.82,symbol(fg)))
for name, w, h in (("social-cover", 1500, 500), ("presentation", 1920, 1080)):
    k = w / 1500
    y = h / 2
    art = f'<rect width="{w}" height="{h}" fill="{INK}"/>'
    for i in range(43):
        t = i / 42
        r = 100 + 165*t
        path = []
        for j in range(145):
            a = j*pi/72
            x1 = r*cos(a) + 44*sin(a*2+t*4)
            y1 = r*sin(a)*1.26 + 40*cos(a*3)
            path.append(f'{x1:.1f},{y1:.1f}')
        art += f'<path transform="translate({(1055+160*t)*k} {y}) scale({k}) rotate({t*115-60})" stroke="{FLARE}" stroke-width="1.5" fill="none" d="M{" ".join(path)}Z"/>\n'
    art += place(90*k,y-79*k,k*1.6,symbol(FLARE)) + place(273*k,y-45*k,k*1.65,letters(PAPER))
    art += type_line(107*k,y-116*k,18*k,"FINALVERSE",PAPER,6)
    art += type_line(106*k,y+142*k,34*k,"Human Intelligence, in Motion.")
    save(name,w,h,art)
