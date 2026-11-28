"""Genera los banners animados de assets/ (banner-light.svg y banner-dark.svg).

Cada SVG es autocontenido (solo CSS, sin scripts ni recursos externos): el
nombre es estatico y una linea escribe y borra las frases de PHRASES con un
cursor parpadeante. Las animaciones usan step-end, asi que los keyframes solo
conservan las paradas donde el valor cambia.

Uso, desde la raiz del repositorio:
    python tools/gen_banner.py
"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "assets"
PHRASES = ["Desarrollo frontend", "Full-stack con React y Django", "Ingeniería en Computación · UNAM"]
TT, DT, HOLD, GAP, LEAD = 80, 40, 1500, 350, 400  # ms
FS, PITCH, X0, BASE = 36, 21.6, 80, 215
PAL = {
    "light": dict(text="#1f2328", muted="#59636e", accent="#0969da"),
    "dark": dict(text="#e6edf3", muted="#9198a1", accent="#2f81f7"),
}
DESC = ("Banner con el nombre Yordi Jiménez y una línea animada que escribe: "
        + "; ".join(PHRASES) + ".")
GENERATED = "<!-- Generado por tools/gen_banner.py; no editar a mano. -->"

# timeline
glyphs = []  # (phrase, idx, char, on, off)
cur = [(0, 0, 1)]  # (time, pos, opacity)
t = LEAD
for p, ph in enumerate(PHRASES):
    n = len(ph)
    s = t
    cur.append((s, 0, 1))
    for i in range(n):
        cur.append((s + (i + 1) * TT, i + 1, 1))
    E = s + n * TT
    D = E + HOLD
    cur.append((E, n, 1))
    cur.append((E + 500, n, 0))
    cur.append((E + 1000, n, 1))
    cur.append((D, n, 1))
    for i in range(n):
        glyphs.append((p, i, ph[i], s + (i + 1) * TT, D + (n - i) * DT))
    for i in range(n - 1, -1, -1):
        cur.append((D + (n - i) * DT, i, 1))
    t = D + n * DT + GAP
T = t


def pc(ms):
    return ("%.3f" % (ms * 100 / T)).rstrip("0").rstrip(".")


def compress(stops):
    """Quita las paradas cuyo valor no cambia respecto a la anterior conservada.

    Es sin perdida porque la animacion usa step-end. Se mantiene siempre la
    primera parada (0%) y la ultima. Devuelve las paradas conservadas.
    """
    kept = []
    last = len(stops) - 1
    for k, (tm, v) in enumerate(stops):
        if kept and k != last and v == kept[-1][1]:
            continue
        kept.append((tm, v))
    # Verificacion: con step-end, el valor en cada instante original (incluidos
    # los descartados) es el de la ultima parada conservada con tiempo <= tm.
    j = 0
    for tm, v in stops:
        while j + 1 < len(kept) and kept[j + 1][0] <= tm:
            j += 1
        assert kept[j][1] == v, (tm, v, kept[j])
    return kept


def build(name):
    c = PAL[name]
    css = []
    css.append(f".n{{font:700 84px -apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif;fill:{c['text']};letter-spacing:-1px}}")
    css.append(f".c{{font:400 {FS}px ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono','Liberation Mono',monospace;fill:{c['muted']};opacity:0;animation-duration:{T}ms;animation-iteration-count:infinite;animation-timing-function:step-end}}")
    css.append(f".k{{fill:{c['accent']}}}")
    css.append(f".m{{animation:m {T}ms step-end infinite}}.o{{animation:o {T}ms step-end infinite}}")
    for gi, (p, i, ch, on, off) in enumerate(glyphs):
        css.append(f"@keyframes g{gi}{{0%{{opacity:0}}{pc(on)}%{{opacity:1}}{pc(off)}%{{opacity:0}}100%{{opacity:0}}}}")
    # cursor: si dos paradas caen en el mismo instante gana la ultima
    mv, op = {}, {}
    for tm, pos, o in cur:
        mv[tm] = pos
        op[tm] = o
    mk = compress(sorted(mv.items()))
    ok = compress(sorted(op.items()))
    m = "".join(f"{pc(tm)}%{{transform:translateX({round(pos * PITCH, 1)}px)}}" for tm, pos in mk)
    o = "".join(f"{pc(tm)}%{{opacity:{v}}}" for tm, v in ok)
    css.append(f"@keyframes m{{{m}}}")
    css.append(f"@keyframes o{{{o}}}")
    css.append("@media (prefers-reduced-motion:reduce){.c,.m,.o{animation:none!important}.c{opacity:0}.c.s{opacity:1}.cur{display:none}}")
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           GENERATED,
           '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 300" width="1200" height="300" role="img" aria-labelledby="t d">',
           '<title id="t">Yordi Jiménez</title>',
           f'<desc id="d">{escape(DESC)}</desc>',
           "<style>" + "\n".join(css) + "</style>",
           f'<rect class="k" x="{X0}" y="64" width="48" height="4"/>',
           f'<text class="n" x="{X0 - 4}" y="160">Yordi Jiménez</text>',
           '<g aria-hidden="true">']
    for gi, (p, i, ch, on, off) in enumerate(glyphs):
        if ch == " ":
            continue
        cls = "c s" if p == 0 else "c"
        out.append(f'<text class="{cls}" style="animation-name:g{gi}" x="{round(X0 + i * PITCH, 1)}" y="{BASE}">{escape(ch)}</text>')
    out.append(f'<g class="cur"><g class="m"><rect class="k o" x="{X0 + 1}" y="{BASE - 31}" width="3" height="42"/></g></g>')
    out.append('</g></svg>')
    OUT.mkdir(exist_ok=True)
    path = OUT / f"banner-{name}.svg"
    path.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print(f"{path.name}: m {len(mv)}->{len(mk)} stops, o {len(op)}->{len(ok)} stops")


for n in PAL:
    build(n)
print("T ms", T, "glyphs", len(glyphs))
