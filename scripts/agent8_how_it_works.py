#!/usr/bin/env python3
"""Draw the Agent8 "how it works" animation on /jenkins/.

Writes static/assets/agent8-how-it-works-{light,dark}.svg (wide, 960x400) and
static/assets/agent8-how-it-works-tall-{light,dark}.svg (for phones). The page
loads them with <img>, which cannot use the site's web fonts, so every label
is drawn as outlines from the IBM Plex files in static/fonts. Run it again
after changing a label:

    pip install fonttools brotli uharfbuzz
    python3 scripts/agent8_how_it_works.py

Three steps loop every 12 s: without Agent8 the build host cannot connect;
install.sh asks the controller which agent it ships and fetches the matching
Agent8 jar; the host connects with the same command. With reduced motion only
the last step shows.
"""
import io
import os

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(SITE, "static", "fonts")
OUT = os.path.join(SITE, "static", "assets")

# Shown in step 2: an Agent8 release and the remoting version it is built for.
RELEASE = "jenkins-2.580.3"
REMOTING = "remoting 3386"

PALETTE = {
    "light": dict(bg="#f6f7f9", card="#ffffff", line="#cdd5de", ink="#0f1c2a", muted="#556574",
                  on_bg="#0b2239", on_ink="#ffffff", term_bg="#0e1b28", term_ink="#d7e3ee",
                  amber="#e8a33d", ok="#17734a", ok_bg="#e6f4ec", err="#b42318", err_bg="#fdecea",
                  warn_bg="#fdf1dc", warn_ink="#7a4705"),
    "dark": dict(bg="#0c141d", card="#121e2a", line="#33465a", ink="#e4ecf3", muted="#8fa1b3",
                 on_bg="#e8a33d", on_ink="#0b2239", term_bg="#07111a", term_ink="#cfdeea",
                 amber="#e8a33d", ok="#4cc38a", ok_bg="#12352a", err="#f97066", err_bg="#3d1a1a",
                 warn_bg="#3a2a10", warn_ink="#f3cf8f"),
}


# ---------------------------------------------------------------- text ----
class Face:
    def __init__(self, fname):
        tt = TTFont(os.path.join(FONTS, fname))
        tt.flavor = None
        buf = io.BytesIO()
        tt.save(buf)
        self.hbfont = hb.Font(hb.Face(buf.getvalue()))
        self.upem = tt["head"].unitsPerEm
        self.glyphs = tt.getGlyphSet()
        self.order = tt.getGlyphOrder()

    def shape(self, s):
        b = hb.Buffer()
        b.add_str(s)
        b.guess_segment_properties()
        hb.shape(self.hbfont, b, {"kern": True, "liga": True})
        return [(self.order[i.codepoint], p.x_advance, p.x_offset, p.y_offset)
                for i, p in zip(b.glyph_infos, b.glyph_positions)]


FACES = {}


def face(family, weight):
    key = f"plex-{family}-{weight}.woff2"
    if key not in FACES:
        FACES[key] = Face(key)
    return FACES[key]


def width(s, size, family="sans", weight=400, ls=0.0):
    f = face(family, weight)
    return sum(a for _, a, _, _ in f.shape(s)) * size / f.upem + ls * max(len(s) - 1, 0)


class Drawing:
    """One SVG: glyph outlines go in <defs> once and are placed with <use>."""

    def __init__(self):
        self.glyphs = {}

    def text(self, x, y, s, size, fill, family="sans", weight=400, anchor="start", ls=0.0):
        f = face(family, weight)
        k = size / f.upem
        w = width(s, size, family, weight, ls)
        x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
        fkey = f"{family[0]}{weight // 100}"
        out = []
        for name, adv, xo, yo in f.shape(s):
            gid = f"{fkey}-{name}"
            if gid not in self.glyphs:
                pen = SVGPathPen(f.glyphs, ntos=lambda v: f"{v:.0f}")
                f.glyphs[name].draw(pen)
                self.glyphs[gid] = pen.getCommands()
            if self.glyphs[gid]:
                out.append(f'<use href="#{gid}" transform="matrix({k:.4f} 0 0 {-k:.4f} '
                           f'{x + xo * k:.1f} {y - yo * k:.1f})"/>')
            x += adv * k + ls
        return f'<g fill="{fill}">{"".join(out)}</g>'

    def defs(self):
        return "<defs>" + "".join(f'<path id="{g}" d="{d}"/>' for g, d in self.glyphs.items() if d) + "</defs>"


def check(x, y, s, color):
    """A check mark (not in the Plex subset) in an s x s box at x, y."""
    return (f'<path d="M{x + s * .15:.1f} {y + s * .55:.1f}l{s * .27:.1f} {s * .27:.1f} '
            f'{s * .45:.1f} -{s * .62:.1f}" fill="none" stroke="{color}" stroke-width="{s * .16:.1f}" '
            'stroke-linecap="round" stroke-linejoin="round"/>')


def style(q, r, pkg, dot, dotback):
    return f"""<style>
.a,.b,.c,.oldjar,.newjar,.q,.r,.pkg,.sha,.build{{animation-duration:12s;animation-iteration-count:infinite;animation-timing-function:ease-in-out}}
.a{{opacity:0;animation-name:pa}}
.b{{opacity:0;animation-name:pb}}
.c{{opacity:1;animation-name:pc}}
.oldjar{{opacity:0;animation-name:oldjar}}
.newjar{{opacity:1;animation-name:newjar}}
.q{{opacity:0;animation-name:q}}
.r{{opacity:0;animation-name:r}}
.pkg{{opacity:0;animation-name:pkg}}
.build{{opacity:1;animation-name:build}}
.dot{{animation:dot 1.6s linear infinite}}
.dot.back{{animation-name:dotback}}
.dot.d2{{animation-delay:-.8s}}
@keyframes pa{{0%,27%{{opacity:1}}30%,97%{{opacity:0}}100%{{opacity:1}}}}
@keyframes pb{{0%,29%{{opacity:0}}32%,60%{{opacity:1}}63%,100%{{opacity:0}}}}
@keyframes pc{{0%,61%{{opacity:0}}64%,96%{{opacity:1}}99%,100%{{opacity:0}}}}
@keyframes oldjar{{0%,50%{{opacity:1}}53%,97%{{opacity:0}}100%{{opacity:1}}}}
@keyframes newjar{{0%,51%{{opacity:0}}54%,96%{{opacity:1}}99%,100%{{opacity:0}}}}
@keyframes q{{0%,32%{{opacity:0;transform:translate(0,0)}}34%{{opacity:1;transform:translate(0,0)}}40%{{opacity:1;transform:{q}}}42%,100%{{opacity:0;transform:{q}}}}}
@keyframes r{{0%,41%{{opacity:0;transform:translate(0,0)}}43%{{opacity:1;transform:translate(0,0)}}48%{{opacity:1;transform:{r}}}50%,100%{{opacity:0;transform:{r}}}}}
@keyframes pkg{{0%,46%{{opacity:0;transform:translate(0,0)}}48%{{opacity:1;transform:translate(0,0)}}53%{{opacity:1;transform:{pkg}}}55%,100%{{opacity:0;transform:{pkg}}}}}
@keyframes build{{0%,70%{{opacity:0}}74%,96%{{opacity:1}}99%,100%{{opacity:0}}}}
@keyframes dot{{0%{{transform:translate(0,0);opacity:0}}10%,90%{{opacity:1}}100%{{transform:{dot};opacity:0}}}}
@keyframes dotback{{0%{{transform:translate(0,0);opacity:0}}10%,90%{{opacity:1}}100%{{transform:{dotback};opacity:0}}}}
@media (prefers-reduced-motion: reduce){{*{{animation:none !important}}}}
</style>"""


TITLE = "How Agent8 works"
DESC = ("Without Agent8, Jenkins' official agent.jar needs Java 21, so a build host on Java 8 cannot "
        "connect. install.sh asks the controller which agent it ships, downloads the matching Agent8 "
        "jar, checks its sha256 and swaps it in. The host then runs the same java -jar agent.jar on "
        "its own Java 8, connects and runs builds.")

CAPTIONS = {
    "a": ("Jenkins' agent.jar now needs Java 21.",
          "A build host stuck on Java 8 can't start it, so it drops off the controller."),
    "b": ("install.sh fetches the Agent8 build for your Jenkins version.",
          "It asks the controller which agent it ships, checks the sha256 and swaps the jar in."),
    "c": ("Same command, same Java 8, current Jenkins.",
          "The host restarts with java -jar agent.jar, connects, and runs builds as an ordinary node."),
}


def wrap(s, size, maxw, weight=400):
    rows, cur = [], ""
    for word in s.split():
        nxt = f"{cur} {word}".strip()
        if cur and width(nxt, size, weight=weight) > maxw:
            rows.append(cur)
            cur = word
        else:
            cur = nxt
    return rows + [cur]


def svg(w, h, css, d, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">\n'
            f'<title>{TITLE}</title>\n<desc>{DESC}</desc>\n{css}\n{d.defs()}\n'
            f'<rect width="{w}" height="{h}" rx="16" fill="{{bg}}"/>\n' + body + "\n</svg>\n")


def card(d, c, x, y, w, h, role, name, java_label, java_on, chip_w, compact=False):
    """A controller or build-host card: role, name and a Java chip."""
    r, n, ch, size = (24, 49, 62, 18) if compact else (30, 58, 72, 19)
    pad = 20 if compact else 22
    chip = (f'fill="{c["warn_bg"]}"' if java_on else f'fill="{c["card"]}" stroke="{c["line"]}"')
    return "\n".join([
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{c["card"]}" stroke="{c["line"]}"/>',
        d.text(x + pad, y + r, role, 11.5, c["muted"], "mono", 600, ls=1),
        d.text(x + pad, y + n, name, size, c["ink"], weight=700),
        f'<rect x="{x + pad}" y="{y + ch}" width="{chip_w}" height="26" rx="6" {chip}/>',
        d.text(x + pad + chip_w / 2, y + ch + 18, java_label, 13,
               c["warn_ink"] if java_on else c["ink"], "mono", anchor="middle"),
    ])


def host_rows(d, c, x, y, w):
    """The command line and the jar status rows on the build host."""
    dollar = d.text(x + 10, y + 19, "$", 12.5, c["amber"], "mono")
    cmd = d.text(x + 10 + width("$ ", 12.5, "mono"), y + 19, "java -jar agent.jar", 12.5, c["term_ink"], "mono")
    ok_w = width("agent.jar = Agent8", 12.5, "mono")
    return "\n".join([
        f'<rect x="{x}" y="{y}" width="{w}" height="28" rx="6" fill="{c["term_bg"]}"/>', dollar, cmd,
        f'<g class="oldjar"><rect x="{x}" y="{y + 38}" width="{w}" height="26" rx="6" fill="{c["err_bg"]}"/>'
        + d.text(x + 10, y + 56, "agent.jar needs Java 21", 12.5, c["err"], "mono") + "</g>",
        f'<g class="newjar"><rect x="{x}" y="{y + 38}" width="{w}" height="26" rx="6" fill="{c["ok_bg"]}"/>'
        + d.text(x + 10, y + 56, "agent.jar = Agent8", 12.5, c["ok"], "mono")
        + check(x + 15 + ok_w, y + 44, 13, c["ok"]) + "</g>",
    ])


def pills(d, c, xs, y, w, labels, size):
    out = []
    for x, label in zip(xs, labels):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="30" rx="15" fill="none" stroke="{c["line"]}"/>')
        out.append(d.text(x + w / 2, y + 20, label, size, c["muted"], weight=600, anchor="middle"))
    for cls, x, label in zip("abc", xs, labels):
        out.append(f'<g class="{cls}"><rect x="{x}" y="{y}" width="{w}" height="30" rx="15" fill="{c["on_bg"]}"/>'
                   + d.text(x + w / 2, y + 20, label, size, c["on_ink"], weight=600, anchor="middle") + "</g>")
    return "\n".join(out)


def bubble(d, c, cls, cx, y, label):
    w = width(label, 11.5, "mono") + 26
    return (f'<g class="{cls}"><rect x="{cx - w / 2:.1f}" y="{y}" width="{w:.1f}" height="24" rx="12" '
            f'fill="{c["card"]}" stroke="{c["line"]}"/>'
            + d.text(cx, y + 16, label, 11.5, c["ink"], "mono", anchor="middle") + "</g>")


def releases(d, c, cx, y, w):
    return (f'<g class="b"><rect x="{cx - w / 2}" y="{y}" width="{w}" height="44" rx="10" fill="{c["card"]}" stroke="{c["line"]}"/>'
            + d.text(cx, y + 19, "GitHub Releases", 12, c["ink"], weight=600, anchor="middle")
            + d.text(cx, y + 35, RELEASE, 11.5, c["muted"], "mono", anchor="middle") + "</g>")


def pkg(d, c, x, y):
    return (f'<g class="pkg"><rect x="{x}" y="{y}" width="80" height="30" rx="7" fill="{c["ok_bg"]}" stroke="{c["ok"]}"/>'
            + d.text(x + 40, y + 20, "agent8", 12, c["ok"], "mono", 600, anchor="middle") + "</g>")


def broken(c, cx, cy):
    return (f'<circle cx="{cx}" cy="{cy}" r="17" fill="{c["err_bg"]}" stroke="{c["err"]}" stroke-width="2"/>'
            f'<path d="M{cx - 7} {cy - 7}l14 14M{cx + 7} {cy - 7}l-14 14" stroke="{c["err"]}" '
            'stroke-width="2.6" stroke-linecap="round"/>')


def build_pill(d, c, cx, y):
    w = width("build #128 passed", 12, weight=600) + 30
    return (f'<g class="build"><rect x="{cx - w / 2:.1f}" y="{y}" width="{w:.1f}" height="26" rx="13" fill="{c["ok_bg"]}"/>'
            + d.text(cx, y + 18, "build #128 passed", 12, c["ok"], weight=600, anchor="middle") + "</g>")


def captions(d, c, cx, y, maxw, title_size, sub_size):
    """Each step's caption, wrapped to maxw. Returns the markup and the height used."""
    out, used = [], 0
    for cls, (title, sub) in CAPTIONS.items():
        rows = [(r, title_size, 600, c["ink"]) for r in wrap(title, title_size, maxw, 600)]
        subs = [(r, sub_size, 400, c["muted"]) for r in wrap(sub, sub_size, maxw)]
        parts, yy = [], y
        for i, (r, size, wt, fill) in enumerate(rows + subs):
            yy += (size * 1.45) if i else 0
            if i == len(rows):
                yy += 4
            parts.append(d.text(cx, yy, r, size, fill, weight=wt, anchor="middle"))
        out.append(f'<g class="{cls}">{"".join(parts)}</g>')
        used = max(used, yy - y)
    return "\n".join(out), used


def wide(theme):
    c, d = PALETTE[theme], Drawing()
    body = [
        pills(d, c, (150, 380, 610), 18, 200, ("1 · Without Agent8", "2 · sh install.sh", "3 · With Agent8"), 13),
        card(d, c, 40, 110, 250, 190, "CONTROLLER", "Current Jenkins", "Java 21 / 25", False, 104),
        d.text(62, 240, "Upgraded on schedule,", 13.5, c["muted"]),
        d.text(62, 260, "security fixes applied.", 13.5, c["muted"]),
        releases(d, c, 480, 66, 170),
        card(d, c, 670, 110, 250, 190, "BUILD HOST", "AIX · RHEL 6 · Solaris", "Java 8", True, 66),
        host_rows(d, c, 692, 222, 206),
        # step 1: no connection
        f'<g class="a"><line x1="290" y1="205" x2="670" y2="205" stroke="{c["line"]}" stroke-width="2" stroke-dasharray="6 6"/>'
        + broken(c, 480, 205)
        + d.text(480, 244, "UnsupportedClassVersionError", 12, c["err"], "mono", anchor="middle")
        + d.text(480, 186, "no connection", 12, c["muted"], "mono", anchor="middle") + "</g>",
        # step 2: install.sh asks the controller, fetches the jar
        f'<g class="b"><line x1="290" y1="205" x2="670" y2="205" stroke="{c["line"]}" stroke-width="2"/></g>',
        bubble(d, c, "q", 601, 168, "which agent?"),
        bubble(d, c, "r", 359, 168, REMOTING),
        pkg(d, c, 440, 120),
        # step 3: connected
        f'<g class="c"><line x1="290" y1="205" x2="670" y2="205" stroke="{c["ok"]}" stroke-width="2.5"/>'
        f'<circle class="dot" cx="305" cy="199" r="4" fill="{c["ok"]}"/>'
        f'<circle class="dot d2" cx="305" cy="199" r="4" fill="{c["ok"]}"/>'
        f'<circle class="dot back" cx="655" cy="211" r="4" fill="{c["amber"]}"/>'
        f'<circle class="dot back d2" cx="655" cy="211" r="4" fill="{c["amber"]}"/>'
        + d.text(480, 186, "connected", 12, c["ok"], "mono", anchor="middle")
        + build_pill(d, c, 480, 226) + "</g>",
    ]
    caps, _ = captions(d, c, 480, 340, 880, 15, 14)
    body.append(caps)
    css = style("translate(-230px,0)", "translate(230px,0)", "translate(255px,140px)",
                "translate(330px,0)", "translate(-330px,0)")
    return svg(960, 400, css, d, "\n".join(body)).replace("{bg}", c["bg"])


def tall(theme):
    """Phone layout: controller on top, build host below, the link between them vertical."""
    c, d = PALETTE[theme], Drawing()
    W, LX = 360, 236          # width, x of the vertical link
    top, bot = 162, 318       # link runs between the two cards
    mid = (top + bot) // 2
    body = [
        pills(d, c, (12, 126, 240), 10, 108, ("1 · Without", "2 · install.sh", "3 · With Agent8"), 12),
        card(d, c, 12, 54, 336, 108, "CONTROLLER", "Current Jenkins", "Java 21 / 25", False, 104, True),
        d.text(148, 130, "Upgraded on schedule,", 13, c["muted"]),
        d.text(148, 148, "security fixes applied.", 13, c["muted"]),
        releases(d, c, 102, mid - 34, 152),
        card(d, c, 12, bot, 336, 172, "BUILD HOST", "AIX · RHEL 6 · Solaris", "Java 8", True, 62, True),
        host_rows(d, c, 32, bot + 98, 296),
        # step 1
        f'<g class="a"><line x1="{LX}" y1="{top}" x2="{LX}" y2="{bot}" stroke="{c["line"]}" stroke-width="2" stroke-dasharray="6 6"/>'
        + broken(c, LX, mid)
        + d.text(LX - 28, mid + 4, "no connection", 12, c["muted"], "mono", anchor="end")
        + d.text(LX - 14, bot - 14, "UnsupportedClassVersionError", 11.5, c["err"], "mono", anchor="end")
        + "</g>",
        # step 2
        f'<g class="b"><line x1="{LX}" y1="{top}" x2="{LX}" y2="{bot}" stroke="{c["line"]}" stroke-width="2"/></g>',
        bubble(d, c, "q", LX + 60, bot - 38, "which agent?"),
        bubble(d, c, "r", LX + 60, top + 14, REMOTING),
        pkg(d, c, 62, mid + 18),
        # step 3
        f'<g class="c"><line x1="{LX}" y1="{top}" x2="{LX}" y2="{bot}" stroke="{c["ok"]}" stroke-width="2.5"/>'
        f'<circle class="dot" cx="{LX - 6}" cy="{top + 10}" r="4" fill="{c["ok"]}"/>'
        f'<circle class="dot d2" cx="{LX - 6}" cy="{top + 10}" r="4" fill="{c["ok"]}"/>'
        f'<circle class="dot back" cx="{LX + 6}" cy="{bot - 10}" r="4" fill="{c["amber"]}"/>'
        f'<circle class="dot back d2" cx="{LX + 6}" cy="{bot - 10}" r="4" fill="{c["amber"]}"/>'
        + d.text(LX + 16, mid + 4, "connected", 12, c["ok"], "mono")
        + build_pill(d, c, 116, mid - 13) + "</g>",
    ]
    caps, used = captions(d, c, W / 2, bot + 172 + 34, W - 32, 15, 13.5)
    body.append(caps)
    h = int(bot + 172 + 34 + used + 22)
    span = bot - top - 20
    q_dy = (top + 14) - (bot - 38)
    # the package drops from below the Releases box onto the host's jar row
    pkg_dx, pkg_dy = 32 + 3 - 62, (bot + 98 + 38) - (mid + 18)
    css = style(f"translate(0,{q_dy}px)", f"translate(0,{-q_dy}px)", f"translate({pkg_dx}px,{pkg_dy}px)",
                f"translate(0,{span}px)", f"translate(0,{-span}px)")
    return svg(W, h, css, d, "\n".join(body)).replace("{bg}", c["bg"]), h


def main():
    for theme in PALETTE:
        with open(os.path.join(OUT, f"agent8-how-it-works-{theme}.svg"), "w") as f:
            f.write(wide(theme))
        s, h = tall(theme)
        with open(os.path.join(OUT, f"agent8-how-it-works-tall-{theme}.svg"), "w") as f:
            f.write(s)
    print(f"wrote 4 files to {OUT}; tall height {h}")


if __name__ == "__main__":
    main()
