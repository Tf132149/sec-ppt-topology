#!/usr/bin/env python3
"""Regenerate the bundled generic icon set (assets/icons/generic/).

Original generic blue line icons for network topology diagrams.

Drawn from scratch with PIL primitives. Device coverage follows a common
security-topology device list; artwork is original and contains no vendor
logos or product names. Output: transparent 256x256 PNGs + contact sheet.
"""
import math, pathlib
from PIL import Image, ImageDraw, ImageFont

S = 4                      # supersample factor
W = 256
BLUE = (20, 100, 184, 255)
DARK = (11, 61, 145, 255)
LIGHT = (227, 240, 251, 255)
WHITE = (255, 255, 255, 255)
RED = (192, 57, 43, 255)
LIGHTRED = (251, 234, 231, 255)
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "icons" / "generic"
OUT.mkdir(parents=True, exist_ok=True)

def sc(v): return v * S
def box(b): return [sc(x) for x in b]

class D:
    def __init__(self):
        self.im = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
    def rr(self, b, r=14, fill=None, outline=BLUE, w=7):
        self.d.rounded_rectangle(box(b), radius=sc(r), fill=fill,
                                 outline=outline, width=sc(w) if outline else 1)
    def rect(self, b, fill=None, outline=BLUE, w=7):
        self.d.rectangle(box(b), fill=fill, outline=outline, width=sc(w) if outline else 1)
    def ell(self, b, fill=None, outline=BLUE, w=7):
        self.d.ellipse(box(b), fill=fill, outline=outline, width=sc(w) if outline else 1)
    def ln(self, pts, w=7, fill=BLUE):
        self.d.line([(sc(x), sc(y)) for x, y in pts], fill=fill, width=sc(w), joint="curve")
        for x, y in (pts[0], pts[-1]):  # round caps
            r = w / 2
            self.d.ellipse(box([x - r, y - r, x + r, y + r]), fill=fill)
    def poly(self, pts, fill=None, outline=BLUE, w=7):
        p = [(sc(x), sc(y)) for x, y in pts]
        if fill: self.d.polygon(p, fill=fill)
        if outline: self.d.line(p + [p[0]], fill=outline, width=sc(w), joint="curve")
    def arc(self, b, a0, a1, w=7, fill=BLUE):
        self.d.arc(box(b), a0, a1, fill=fill, width=sc(w))
    def dot(self, cx, cy, r=6, fill=BLUE):
        self.ell([cx - r, cy - r, cx + r, cy + r], fill=fill, outline=None)
    def save(self, path):
        self.im.resize((W, W), Image.LANCZOS).save(path)

# ---------- emblem primitives (cx, cy, s=half-size) ----------
def shield(d, cx, cy, s, fill=LIGHT):
    pts = []
    for t in [i / 20 for i in range(21)]:            # right side curve to bottom point
        ang = t * math.pi / 2
        pts.append((cx + s * math.cos(ang) ** 0.7, cy - s + (2 * s) * (1 - math.cos(ang)) ** 0.8 + s * 0.0))
    pts = [(cx - s, cy - s), (cx + s, cy - s)] + pts[1:] + \
          [(2 * cx - x, y) for x, y in reversed(pts[:-1])]
    # simpler symmetric shield polygon
    pts = [(cx - s, cy - s * 0.95), (cx + s, cy - s * 0.95), (cx + s, cy - s * 0.1),
           (cx + s * 0.72, cy + s * 0.55), (cx, cy + s * 1.05),
           (cx - s * 0.72, cy + s * 0.55), (cx - s, cy - s * 0.1)]
    d.poly(pts, fill=fill, w=7)

def check(d, cx, cy, s):
    d.ln([(cx - s, cy), (cx - s * 0.25, cy + s * 0.7), (cx + s, cy - s * 0.7)], w=8)

def target(d, cx, cy, s):
    for r in (s, s * 0.62, s * 0.28):
        d.ell([cx - r, cy - r, cx + r, cy + r], fill=WHITE if r == s else None, w=6)
    d.dot(cx, cy, 5)

def eye(d, cx, cy, s):
    d.poly([(cx - s, cy), (cx - s * 0.4, cy - s * 0.62), (cx + s * 0.4, cy - s * 0.62),
            (cx + s, cy), (cx + s * 0.4, cy + s * 0.62), (cx - s * 0.4, cy + s * 0.62)], fill=WHITE, w=6)
    d.ell([cx - s * 0.32, cy - s * 0.32, cx + s * 0.32, cy + s * 0.32], fill=LIGHT, w=6)
    d.dot(cx, cy, 6)

def gear(d, cx, cy, s):
    pts = []
    for i in range(16):
        r = s if i % 2 == 0 else s * 0.74
        a = i * math.pi / 8
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.poly(pts, fill=LIGHT, w=6)
    d.ell([cx - s * 0.36, cy - s * 0.36, cx + s * 0.36, cy + s * 0.36], fill=WHITE, w=6)

def lock(d, cx, cy, s):
    d.arc([cx - s * 0.55, cy - s, cx + s * 0.55, cy + s * 0.1], 180, 360, w=7)
    d.rr([cx - s * 0.8, cy - s * 0.15, cx + s * 0.8, cy + s], r=8, fill=LIGHT, w=7)
    d.dot(cx, cy + s * 0.35, 7)

def magnifier(d, cx, cy, s):
    d.ell([cx - s, cy - s, cx + s * 0.55, cy + s * 0.55], fill=(255, 255, 255, 160), w=8)
    d.ln([(cx + s * 0.38, cy + s * 0.38), (cx + s, cy + s)], w=10)

def bug(d, cx, cy, s):
    d.ell([cx - s * 0.55, cy - s * 0.7, cx + s * 0.55, cy + s * 0.85], fill=LIGHT, w=6)
    d.ln([(cx, cy - s * 0.7), (cx, cy + s * 0.85)], w=5)
    for dy in (-0.35, 0.05, 0.45):
        d.ln([(cx - s * 0.5, cy + s * dy), (cx - s, cy + s * (dy - 0.3))], w=5)
        d.ln([(cx + s * 0.5, cy + s * dy), (cx + s, cy + s * (dy - 0.3))], w=5)
    d.ln([(cx - s * 0.25, cy - s * 0.65), (cx - s * 0.6, cy - s)], w=5)
    d.ln([(cx + s * 0.25, cy - s * 0.65), (cx + s * 0.6, cy - s)], w=5)

def chart(d, cx, cy, s):
    d.ln([(cx - s, cy + s), (cx + s, cy + s)], w=6)
    for i, h in enumerate((0.5, 0.95, 1.45)):
        x = cx - s * 0.75 + i * s * 0.62
        d.rect([x, cy + s - s * h, x + s * 0.42, cy + s], fill=LIGHT, w=5)

def doc(d, cx, cy, s):
    d.rr([cx - s * 0.72, cy - s, cx + s * 0.72, cy + s], r=6, fill=WHITE, w=6)
    for i, dy in enumerate((-0.45, -0.05, 0.35)):
        d.ln([(cx - s * 0.42, cy + s * dy), (cx + s * (0.42 if i < 2 else 0.1), cy + s * dy)], w=5)

def grid(d, cx, cy, s):
    for dx in (-0.85, 0.05):
        for dy in (-0.85, 0.05):
            d.rr([cx + s * dx, cy + s * dy, cx + s * (dx + 0.8), cy + s * (dy + 0.8)],
                 r=4, fill=LIGHT, w=5)

def pulse(d, cx, cy, s):
    d.ln([(cx - s, cy), (cx - s * 0.45, cy), (cx - s * 0.2, cy - s * 0.75),
          (cx + s * 0.15, cy + s * 0.75), (cx + s * 0.4, cy), (cx + s, cy)], w=7)

def arrows_lr(d, cx, cy, s):
    d.ln([(cx - s, cy - s * 0.38), (cx + s * 0.72, cy - s * 0.38)], w=7)
    d.poly([(cx + s, cy - s * 0.38), (cx + s * 0.55, cy - s * 0.72), (cx + s * 0.55, cy - s * 0.04)],
           fill=BLUE, outline=None)
    d.ln([(cx + s, cy + s * 0.38), (cx - s * 0.72, cy + s * 0.38)], w=7)
    d.poly([(cx - s, cy + s * 0.38), (cx - s * 0.55, cy + s * 0.04), (cx - s * 0.55, cy + s * 0.72)],
           fill=BLUE, outline=None)

def cloud_shape(d, cx, cy, s, fill=LIGHT):
    # filled cloud: circles + base, then outline arcs
    d.ell([cx - s, cy - s * 0.25, cx - s * 0.05, cy + s * 0.62], fill=fill, outline=None)
    d.ell([cx - s * 0.62, cy - s * 0.78, cx + s * 0.42, cy + s * 0.62], fill=fill, outline=None)
    d.ell([cx + s * 0.12, cy - s * 0.38, cx + s, cy + s * 0.62], fill=fill, outline=None)
    d.rect([cx - s * 0.72, cy, cx + s * 0.72, cy + s * 0.62], fill=fill, outline=None)
    d.arc([cx - s, cy - s * 0.25, cx - s * 0.05, cy + s * 0.62], 95, 275, w=7)
    d.arc([cx - s * 0.62, cy - s * 0.78, cx + s * 0.42, cy + s * 0.62], 180, 355, w=7)
    d.arc([cx + s * 0.12, cy - s * 0.38, cx + s, cy + s * 0.62], 265, 85, w=7)
    d.ln([(cx - s * 0.72, cy + s * 0.62), (cx + s * 0.72, cy + s * 0.62)], w=7)

def globe(d, cx, cy, s):
    d.ell([cx - s, cy - s, cx + s, cy + s], fill=LIGHT, w=7)
    d.ell([cx - s * 0.45, cy - s, cx + s * 0.45, cy + s], w=5)
    d.ln([(cx - s, cy), (cx + s, cy)], w=5)
    d.arc([cx - s * 0.88, cy - s * 1.25, cx + s * 0.88, cy - s * 0.05], 25, 155, w=5)
    d.arc([cx - s * 0.88, cy + s * 0.05, cx + s * 0.88, cy + s * 1.25], 205, 335, w=5)

def brick(d, cx, cy, w, h, color=BLUE, fill=LIGHT):
    d.rr([cx - w, cy - h, cx + w, cy + h], r=8, fill=fill, outline=color, w=7)
    rows = 3
    for i in range(1, rows):
        y = cy - h + 2 * h * i / rows
        d.ln([(cx - w, y), (cx + w, y)], w=5, fill=color)
    for i in range(rows):
        y0 = cy - h + 2 * h * i / rows; y1 = cy - h + 2 * h * (i + 1) / rows
        offs = (-0.33, 0.33) if i % 2 == 0 else (0.0, -0.66, 0.66)
        for o in offs:
            d.ln([(cx + w * o, y0), (cx + w * o, y1)], w=5, fill=color)

def user(d, cx, cy, s):
    d.ell([cx - s * 0.42, cy - s, cx + s * 0.42, cy - s * 0.16], fill=LIGHT, w=7)
    d.arc([cx - s * 0.95, cy - s * 0.05, cx + s * 0.95, cy + s * 1.5], 180, 360, w=7)
    d.ln([(cx - s * 0.95, cy + s * 0.72), (cx + s * 0.95, cy + s * 0.72)], w=7)

def database(d, cx, cy, s):
    d.ell([cx - s * 0.85, cy - s, cx + s * 0.85, cy - s * 0.35], fill=LIGHT, w=7)
    d.ln([(cx - s * 0.85, cy - s * 0.67), (cx - s * 0.85, cy + s * 0.67)], w=7)
    d.ln([(cx + s * 0.85, cy - s * 0.67), (cx + s * 0.85, cy + s * 0.67)], w=7)
    d.arc([cx - s * 0.85, cy - s * 0.32, cx + s * 0.85, cy + s * 0.32], 15, 165, w=5)
    d.arc([cx - s * 0.85, cy + s * 0.35, cx + s * 0.85, cy + s], 15, 165, w=7)

def wifi(d, cx, cy, s):
    for r in (s, s * 0.68, s * 0.36):
        d.arc([cx - r, cy - r, cx + r, cy + r], 215, 325, w=9)
    d.dot(cx, cy + s * 0.18, 8)

# ---------- containers ----------
def appliance(emblem):
    def f(d):
        d.rr([46, 54, 210, 186], r=16, fill=WHITE, w=8)
        d.ln([(46, 160), (210, 160)], w=5)
        d.dot(66, 173, 5); d.dot(88, 173, 5)
        d.ln([(150, 173), (190, 173)], w=5)
        emblem(d, 128, 106, 40)
    return f

def monitor(emblem):
    def f(d):
        d.rr([42, 48, 214, 172], r=14, fill=WHITE, w=8)
        d.ln([(128, 172), (128, 198)], w=8)
        d.ln([(88, 206), (168, 206)], w=8)
        emblem(d, 128, 110, 42)
    return f

def shield_icon(emblem=None):
    def f(d):
        shield(d, 128, 122, 78)
        if emblem: emblem(d, 128, 118, 36)
    return f

def cloud_icon(emblem=None):
    def f(d):
        cloud_shape(d, 128, 118, 84)
        if emblem: emblem(d, 128, 122, 30)
    return f

def switch_icon(stacked=False, small=False):
    def f(d):
        ys = [66, 138] if stacked else [92]
        wdt = 66 if small else 86
        hgt = 60 if stacked else 74
        for y in ys:
            d.rr([128 - wdt, y, 128 + wdt, y + hgt], r=12, fill=LIGHT, w=8)
            arrows_lr(d, 128, y + hgt // 2, 46)
            d.dot(128 - wdt + 18, y + 14, 4)
        if stacked:
            d.ln([(96, 126), (96, 138)], w=6); d.ln([(160, 126), (160, 138)], w=6)
    return f

def building(kind):
    def f(d):
        if kind == "hospital":
            d.rr([62, 78, 194, 208], r=8, fill=WHITE, w=8)
            d.ln([(128, 96), (128, 140)], w=11); d.ln([(106, 118), (150, 118)], w=11)
            for x in (86, 128, 170):
                d.rect([x - 13, 162, x + 13, 186], fill=LIGHT, w=5)
        elif kind == "gov":
            d.poly([(128, 42), (208, 88), (48, 88)], fill=LIGHT, w=8)
            for x in (72, 104, 136, 168):
                d.ln([(x, 104), (x, 182)], w=9)
            d.ln([(48, 196), (208, 196)], w=9); d.ln([(40, 214), (216, 214)], w=9)
        elif kind == "hq":
            d.rr([78, 70, 178, 212], r=8, fill=WHITE, w=8)
            d.ln([(128, 70), (128, 36)], w=7)
            d.poly([(128, 36), (162, 46), (128, 58)], fill=BLUE, outline=None)
            for r in range(3):
                for c in range(3):
                    x = 98 + c * 30; y = 92 + r * 34
                    d.rect([x, y, x + 18, y + 20], fill=LIGHT, w=4)
            d.rect([114, 182, 142, 212], fill=LIGHT, w=5)
        elif kind == "dc":
            d.rr([52, 62, 204, 204], r=10, fill=WHITE, w=8)
            for i in range(3):
                y = 84 + i * 40
                d.rr([72, y, 184, y + 28], r=6, fill=LIGHT, w=5)
                d.dot(88, y + 14, 4); d.ln([(110, y + 14), (160, y + 14)], w=5)
        elif kind == "factory":
            d.poly([(48, 208), (48, 118), (104, 150), (104, 118), (160, 150), (160, 208)],
                   fill=WHITE, w=8)
            d.rect([172, 66, 202, 208], fill=LIGHT, w=8)
            for x in (70, 118):
                d.rect([x, 168, x + 26, 192], fill=LIGHT, w=5)
    return f

# ---------- standalone icons ----------
def i_router(d):
    d.ln([(76, 108), (56, 52)], w=8); d.ln([(180, 108), (200, 52)], w=8)
    d.dot(54, 46, 7); d.dot(202, 46, 7)
    d.rr([44, 108, 212, 182], r=14, fill=LIGHT, w=8)
    arrows_lr(d, 128, 145, 46)

def i_gateway(d):
    d.arc([58, 58, 198, 218], 180, 360, w=9)
    d.ln([(58, 138), (58, 202)], w=9); d.ln([(198, 138), (198, 202)], w=9)
    arrows_lr(d, 128, 150, 42)

def i_server(d):
    for i in range(3):
        y = 56 + i * 54
        d.rr([52, y, 204, y + 42], r=9, fill=LIGHT if i % 2 == 0 else WHITE, w=8)
        d.dot(74, y + 21, 5); d.ln([(100, y + 21), (168, y + 21)], w=6)

def i_laptop(d):
    d.rr([56, 58, 200, 162], r=10, fill=WHITE, w=8)
    gear(d, 128, 110, 30)
    d.poly([(44, 196), (212, 196), (196, 166), (60, 166)], fill=LIGHT, w=8)

def i_desktop(d):
    monitor(lambda d, cx, cy, s: (d.ln([(cx - s, cy - s * 0.4), (cx + s, cy - s * 0.4)], w=6),
                                  d.dot(cx - s * 0.6, cy + s * 0.25, 6),
                                  d.ln([(cx - s * 0.2, cy + s * 0.25), (cx + s * 0.7, cy + s * 0.25)], w=6)))(d)

def i_phone(d):
    d.rr([84, 36, 172, 220], r=16, fill=WHITE, w=8)
    d.ln([(84, 66), (172, 66)], w=5); d.ln([(84, 192), (172, 192)], w=5)
    d.dot(128, 206, 5)
    wifi(d, 128, 138, 30)

def i_mail(d):
    d.rr([40, 72, 216, 188], r=12, fill=WHITE, w=8)
    d.ln([(44, 80), (128, 146), (212, 80)], w=8)

def i_key(d):
    d.ell([44, 84, 128, 168], fill=LIGHT, w=9)
    d.ell([72, 112, 100, 140], fill=WHITE, w=6)
    d.ln([(118, 116), (206, 62)], w=11)
    d.ln([(176, 80), (196, 104)], w=10)
    d.ln([(150, 96), (168, 118)], w=10)

def i_token(d):
    d.rr([78, 44, 178, 212], r=18, fill=WHITE, w=8)
    d.rr([96, 68, 160, 106], r=6, fill=LIGHT, w=6)
    for r in range(3):
        for c in range(3):
            d.dot(104 + c * 24, 134 + r * 26, 6)

def i_branch(d):
    d.ell([104, 36, 152, 84], fill=LIGHT, w=7)
    for x in (56, 128, 200):
        d.ell([x - 24, 168, x + 24, 216], fill=WHITE, w=7)
        d.ln([(128, 84), (128, 118), (x, 118), (x, 168)], w=6)

def i_robot(d):
    d.ln([(128, 62), (128, 36)], w=7); d.dot(128, 30, 8)
    d.rr([62, 62, 194, 160], r=20, fill=LIGHT, w=8)
    d.dot(100, 106, 9); d.dot(156, 106, 9)
    d.arc([102, 116, 154, 152], 15, 165, w=7)
    d.ln([(62, 112), (40, 112)], w=8); d.ln([(194, 112), (216, 112)], w=8)
    d.rr([88, 172, 168, 216], r=10, fill=WHITE, w=8)
    d.dot(128, 194, 7)

def i_mask(d):
    d.poly([(62, 62), (194, 62), (186, 150), (128, 212), (70, 150)], fill=LIGHT, w=8)
    d.ell([84, 102, 116, 124], fill=WHITE, w=6)
    d.ell([140, 102, 172, 124], fill=WHITE, w=6)
    d.arc([96, 138, 160, 182], 20, 160, w=7)

def i_whitehat(d):
    d.ell([96, 108, 160, 172], fill=LIGHT, w=8)
    d.arc([52, 128, 204, 252], 180, 360, w=8)
    d.ln([(52, 190), (204, 190)], w=8)
    d.arc([82, 34, 174, 122], 180, 360, w=9)
    d.ln([(82, 78), (174, 78)], w=7)
    d.ln([(44, 92), (212, 92)], w=11)

def i_cap(d):
    d.poly([(128, 66), (218, 108), (128, 150), (38, 108)], fill=LIGHT, w=8)
    d.arc([82, 122, 174, 196], 10, 170, w=8)
    d.ln([(218, 108), (218, 164)], w=7); d.dot(218, 174, 8)

def i_ap(d):
    wifi(d, 128, 108, 58)
    d.rr([58, 150, 198, 198], r=12, fill=LIGHT, w=8)
    d.dot(84, 174, 5); d.ln([(112, 174), (168, 174)], w=6)

def i_sensor(d):
    d.poly([(62, 52), (194, 52), (148, 128), (148, 190), (108, 190), (108, 128)],
           fill=LIGHT, w=8)
    pulse(d, 128, 84, 34)

def i_ddos(d):
    shield(d, 128, 128, 76)
    for r in (30, 48):
        d.arc([128 - r, 128 - r, 128 + r, 128 + r], 200, 340, w=7)
    d.ln([(104, 150), (152, 104)], w=8)

def i_antiapt(d):
    target(d, 118, 118, 62)
    shield(d, 172, 168, 40)
    check(d, 172, 164, 16)

def i_vuln(d):
    bug(d, 104, 104, 54)
    magnifier(d, 140, 140, 62)

def i_db_audit(d):
    database(d, 98, 116, 64)
    d.ell([128, 138, 224, 222], fill=WHITE, w=7)
    eye(d, 176, 180, 38)

def i_soc(d):
    monitor(lambda d, cx, cy, s: (shield(d, cx - 22, cy, 30), chart(d, cx + 34, cy + 6, 26)))(d)

def i_mgmt_platform(d):
    monitor(lambda d, cx, cy, s: grid(d, cx, cy, 40))(d)

def i_uba(d):
    user(d, 88, 118, 60)
    chart(d, 182, 146, 44)

def i_terminal_dlp(d):
    monitor(lambda d, cx, cy, s: (doc(d, cx - 16, cy, 34), lock(d, cx + 34, cy + 18, 24)))(d)

def i_host_protect(d):
    monitor(lambda d, cx, cy, s: shield(d, cx, cy, 38))(d)

def i_vm_shield(d):
    d.rr([52, 62, 156, 146], r=10, fill=WHITE, w=7)
    d.rr([100, 104, 204, 188], r=10, fill=LIGHT, w=7)
    shield(d, 152, 146, 30)

def i_vm_fw(d):
    d.rr([46, 58, 168, 150], r=10, fill=WHITE, w=6)
    brick(d, 140, 148, 66, 48)

def i_smart_fw(d):
    brick(d, 128, 162, 82, 52)
    d.ell([94, 30, 162, 98], fill=WHITE, w=8)
    d.ln([(112, 98), (112, 112)], w=8); d.ln([(144, 98), (144, 112)], w=8)
    d.ln([(128, 48), (128, 82)], w=7)
    d.ln([(112, 64), (144, 64)], w=6)
    for a in (200, 245, 290, 335):
        import math as _m
        x1 = 128 + 52 * _m.cos(_m.radians(a)); y1 = 64 + 52 * _m.sin(_m.radians(a))
        x2 = 128 + 66 * _m.cos(_m.radians(a)); y2 = 64 + 66 * _m.sin(_m.radians(a))
        if y2 < 108: d.ln([(x1, y1), (x2, y2)], w=7)

def i_ngfw(d):
    brick(d, 128, 132, 84, 66)
    shield(d, 128, 128, 34)

def i_fw(d):
    brick(d, 128, 128, 88, 72)

def i_cloud_fw(d):
    cloud_shape(d, 128, 104, 80)
    brick(d, 128, 178, 52, 30)

def i_internet_line(d):
    globe(d, 100, 112, 68)
    d.ln([(148, 158), (186, 186)], w=9)
    d.rr([182, 176, 224, 218], r=8, fill=LIGHT, w=7)
    d.ln([(196, 176), (196, 160)], w=7); d.ln([(212, 176), (212, 160)], w=7)

def i_edu(d):
    globe(d, 128, 140, 62)
    d.poly([(128, 40), (196, 70), (128, 100), (60, 70)], fill=LIGHT, w=7)

def i_industrial_audit(d):
    building("factory")(d)
    d.ell([150, 140, 226, 216], fill=WHITE, w=7)
    doc(d, 188, 178, 30)

def i_industrial_vuln(d):
    building("factory")(d)
    d.ell([146, 136, 228, 218], fill=WHITE, w=7)
    magnifier(d, 184, 174, 34)

def i_cycle_gear(d):
    gear(d, 128, 128, 52)
    d.arc([52, 52, 204, 204], 300, 130, w=8)
    d.poly([(196, 66), (214, 92), (182, 96)], fill=BLUE, outline=None)

def i_diamond(d):
    d.poly([(128, 52), (196, 128), (128, 204), (60, 128)], fill=LIGHT, w=8)
    d.poly([(128, 92), (158, 128), (128, 164), (98, 128)], fill=WHITE, w=6)

# ---------- extra 23 (union coverage) ----------
def i_ai_gateway(d):
    d.arc([52, 66, 204, 226], 180, 360, w=9)
    d.ln([(52, 146), (52, 204)], w=9); d.ln([(204, 146), (204, 204)], w=9)
    d.rr([98, 104, 158, 164], r=10, fill=LIGHT, w=7)
    for x in (110, 128, 146):
        d.ln([(x, 104), (x, 88)], w=6); d.ln([(x, 164), (x, 180)], w=6)
    d.dot(128, 134, 9)
    d.ln([(128, 134), (110, 118)], w=5); d.ln([(128, 134), (146, 118)], w=5)

def i_bastion(d):
    d.poly([(64, 216), (64, 92), (88, 92), (88, 68), (112, 68), (112, 92),
            (144, 92), (144, 68), (168, 68), (168, 92), (192, 92), (192, 216)],
           fill=LIGHT, w=8)
    d.arc([104, 150, 152, 216], 180, 360, w=7)
    d.ln([(104, 183), (104, 216)], w=7); d.ln([(152, 183), (152, 216)], w=7)
    lock(d, 128, 122, 22)

def i_nac(d):
    d.rr([62, 52, 168, 204], r=12, fill=WHITE, w=8)
    user(d, 104, 112, 34)
    d.ln([(84, 168), (146, 168)], w=6); d.ln([(84, 188), (126, 188)], w=6)
    d.ell([146, 150, 216, 220], fill=LIGHT, w=7)
    check(d, 181, 184, 20)

def i_behavior(d):
    globe(d, 104, 112, 62)
    for i, y in enumerate((168, 192, 216)):
        d.ln([(62, y), (194, y)], w=7)
        d.dot(96 + i * 36, y, 10)

def i_situational(d):
    d.ell([48, 48, 208, 208], fill=LIGHT, w=8)
    d.ell([80, 80, 176, 176], w=5)
    d.ell([108, 108, 148, 148], w=5)
    d.ln([(128, 128), (184, 76)], w=8)
    d.dot(128, 128, 7); d.dot(168, 104, 7); d.dot(96, 158, 7)

def i_probe(d):
    d.ln([(128, 214), (128, 128)], w=9)
    d.poly([(92, 214), (164, 214), (146, 184), (110, 184)], fill=LIGHT, w=7)
    d.dot(128, 112, 12)
    for r in (36, 60, 84):
        d.arc([128 - r, 112 - r, 128 + r, 112 + r], 205, 335, w=8)

def i_sandbox(d):
    d.poly([(128, 44), (204, 86), (204, 170), (128, 212), (52, 170), (52, 86)],
           fill=LIGHT, w=8)
    d.ln([(52, 86), (128, 128), (204, 86)], w=6)
    d.ln([(128, 128), (128, 212)], w=6)
    bug(d, 128, 104, 30)

def i_ztna(d):
    shield(d, 128, 124, 78)
    user(d, 128, 122, 40)
    d.ell([158, 152, 222, 216], fill=WHITE, w=7)
    check(d, 190, 182, 18)

def i_log_audit(d):
    doc(d, 108, 122, 72)
    magnifier(d, 162, 162, 52)

def i_edr(d):
    monitor(lambda d, cx, cy, s: (shield(d, cx - 24, cy, 32), pulse(d, cx + 36, cy, 28)))(d)

def i_ngsoc(d):
    monitor(lambda d, cx, cy, s: (eye(d, cx, cy - 14, 38), chart(d, cx, cy + 34, 30)))(d)

def i_ddos2(d):
    d.arc([44, 60, 212, 196], 180, 360, w=9)
    d.ln([(44, 128), (212, 128)], w=7)
    d.ln([(128, 128), (128, 188)], w=8)
    d.arc([128, 176, 168, 216], 0, 180, w=8)
    for x in (76, 104, 152, 180):
        d.ln([(x, 36), (x - 10, 58)], w=7)

def i_fw_circle(d):
    d.ell([44, 44, 212, 212], fill=LIGHT, w=8)
    brick(d, 128, 128, 56, 42)

def i_fw_wall(d):
    brick(d, 128, 124, 92, 80)
    d.ln([(44, 214), (212, 214)], w=9)


ICONS = {
    "APT": appliance(lambda d, cx, cy, s: target(d, cx, cy, 38)),
    "ASG": appliance(lambda d, cx, cy, s: (shield(d, cx, cy, 36), check(d, cx, cy - 2, 16))),
    "FWLA": appliance(lambda d, cx, cy, s: chart(d, cx, cy, 36)),
    "IPS_IDS": appliance(lambda d, cx, cy, s: pulse(d, cx, cy, 40)),
    "NPS": appliance(lambda d, cx, cy, s: cloud_shape(d, cx, cy, 42)),
    "SMAC审计": appliance(lambda d, cx, cy, s: (doc(d, cx - 12, cy, 32), magnifier(d, cx + 22, cy + 18, 24))),
    "SMAC管理": appliance(lambda d, cx, cy, s: grid(d, cx, cy, 38)),
    "SMAC管理审计": appliance(lambda d, cx, cy, s: (grid(d, cx - 14, cy, 30), doc(d, cx + 28, cy + 8, 26))),
    "SMC": monitor(lambda d, cx, cy, s: gear(d, cx, cy, 38)),
    "SSG": shield_icon(lambda d, cx, cy, s: d.poly(
        [(cx, cy - 30), (cx + 26, cy), (cx, cy + 30), (cx - 26, cy)], fill=WHITE, w=6)),
    "SSL_VPN": shield_icon(lambda d, cx, cy, s: lock(d, cx, cy, 32)),
    "SecFox": appliance(lambda d, cx, cy, s: eye(d, cx, cy, 40)),
    "SecWAF": shield_icon(lambda d, cx, cy, s: globe(d, cx, cy, 30)),
    "UBA": i_uba,
    "UMP": monitor(lambda d, cx, cy, s: (gear(d, cx - 20, cy, 30), grid(d, cx + 34, cy, 24))),
    "WAF": shield_icon(lambda d, cx, cy, s: arrows_lr(d, cx, cy, 30)),
    "WIFI": lambda d: wifi(d, 128, 150, 84),
    "WOG": appliance(lambda d, cx, cy, s: arrows_lr(d, cx, cy, 38)),
    "vn防火墙": i_vm_fw,
    "下一代防火墙": i_ngfw,
    "主机防护": i_host_protect,
    "二级交换机": switch_icon(small=True),
    "云": cloud_icon(),
    "云内网": cloud_icon(lambda d, cx, cy, s: (d.dot(cx - 30, cy + 14, 8), d.dot(cx + 30, cy + 14, 8),
                                              d.dot(cx, cy - 20, 8),
                                              d.ln([(cx - 30, cy + 14), (cx, cy - 20), (cx + 30, cy + 14)], w=6))),
    "云守": cloud_icon(lambda d, cx, cy, s: shield(d, cx, cy, 26)),
    "云安全": cloud_icon(lambda d, cx, cy, s: (shield(d, cx, cy, 26), check(d, cx, cy - 2, 12))),
    "云计算": cloud_icon(lambda d, cx, cy, s: gear(d, cx, cy, 24)),
    "云防火墙": i_cloud_fw,
    "互联网": lambda d: globe(d, 128, 128, 82),
    "互联网线路": i_internet_line,
    "交换机": switch_icon(),
    "分支": i_branch,
    "动态口令": i_token,
    "医院": building("hospital"),
    "反APT": i_antiapt,
    "台式机": i_desktop,
    "天御云": cloud_icon(lambda d, cx, cy, s: eye(d, cx, cy, 28)),
    "天御云镜": cloud_icon(lambda d, cx, cy, s: magnifier(d, cx, cy, 26)),
    "天擎": shield_icon(lambda d, cx, cy, s: check(d, cx, cy, 28)),
    "天机": i_cycle_gear,
    "安全管理分析": shield_icon(lambda d, cx, cy, s: chart(d, cx, cy + 4, 28)),
    "安全运营中心": i_soc,
    "工业审计": i_industrial_audit,
    "工业漏扫": i_industrial_vuln,
    "总部": building("hq"),
    "手机": i_phone,
    "抗DDoS": i_ddos,
    "政府": building("gov"),
    "教育网": i_edu,
    "数据中心": building("dc"),
    "数据库审计": i_db_audit,
    "无线AP": i_ap,
    "智慧防火墙": i_smart_fw,
    "服务器": i_server,
    "机器人": i_robot,
    "核心交换机": switch_icon(stacked=True),
    "流量传感器": i_sensor,
    "漏洞扫描": i_vuln,
    "用户": lambda d: user(d, 128, 128, 80),
    "白帽子": i_whitehat,
    "秘钥": i_key,
    "笔记本": i_laptop,
    "管理平台": i_mgmt_platform,
    "终端DLP": i_terminal_dlp,
    "网关": i_gateway,
    "虚拟化安全": i_vm_shield,
    "虚拟化防火墙": i_vm_fw,
    "路由器": i_router,
    "邮件": i_mail,
    "防火墙": i_fw,
    "黑客": i_mask,
    "AI安全网关": i_ai_gateway,
    "DLP": appliance(lambda d, cx, cy, s: (doc(d, cx - 14, cy, 34), shield(d, cx + 30, cy + 16, 24))),
    "EDR": i_edr,
    "IPS_IDS_样式2": shield_icon(lambda d, cx, cy, s: pulse(d, cx, cy, 32)),
    "NGSOC": i_ngsoc,
    "上网行为管理": i_behavior,
    "下一代防火墙_红色": lambda d: (brick(d, 128, 132, 84, 66, color=RED, fill=LIGHTRED),
                                    shield(d, 128, 128, 34)),
    "云安全_样式2": cloud_icon(lambda d, cx, cy, s: lock(d, cx, cy, 24)),
    "准入控制": i_nac,
    "堡垒机": i_bastion,
    "威胁探针": i_probe,
    "态势感知": i_situational,
    "抗DDoS_样式2": i_ddos2,
    "数据库审计_样式2": lambda d: (database(d, 98, 116, 64),
                                    d.ell([128, 138, 224, 222], fill=WHITE, w=7),
                                    check(d, 176, 180, 22)),
    "日志审计": i_log_audit,
    "沙箱": i_sandbox,
    "漏洞扫描_样式2": shield_icon(lambda d, cx, cy, s: bug(d, cx, cy, 30)),
    "虚拟化防火墙_红色": lambda d: (d.rr([46, 58, 168, 150], r=10, fill=WHITE, outline=RED, w=6),
                                    brick(d, 140, 148, 66, 48, color=RED, fill=LIGHTRED)),
    "防火墙_圆形": i_fw_circle,
    "防火墙_红色": lambda d: brick(d, 128, 128, 88, 72, color=RED, fill=LIGHTRED),
    "防火墙砖墙": i_fw_wall,
    "防火墙砖墙红": lambda d: (brick(d, 128, 124, 92, 80, color=RED, fill=LIGHTRED),
                                d.ln([(44, 214), (212, 214)], w=9, fill=RED)),
    "零信任ZTNA": i_ztna,
}

def main():
    for name, fn in ICONS.items():
        d = D(); fn(d); d.save(OUT / f"{name}.png")
    print("icons:", len(ICONS))
    # contact sheet with labels
    names = list(ICONS)
    cols, cell_w, cell_h = 8, 150, 168
    rows = (len(names) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), "white")
    dr = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", 19)
    for i, name in enumerate(names):
        im = Image.open(OUT / f"{name}.png").convert("RGBA")
        im.thumbnail((112, 112))
        x, y = (i % cols) * cell_w, (i // cols) * cell_h
        sheet.paste(im, (x + (cell_w - im.width) // 2, y + 8), im)
        tw = dr.textlength(name, font=font)
        dr.text((x + (cell_w - tw) / 2, y + 128), name, fill=(30, 30, 30), font=font)
    sheet.save(pathlib.Path(__file__).resolve().parent.parent / "examples" / "generic-icons.png")
    print("sheet:", sheet.size)

if __name__ == "__main__":
    main()
