"""Desktop cat. No extra libraries needed (Windows, Python 3).

Click: it gets spooked and runs    Drag: pick it up / throw it
Stroke with the mouse: it purrs    Right-click: menu (feed, play, tricks, quit)
It also reminds you to drink water and take breaks, and waits until you pause.
"""
import ctypes
import json
import math
import os
import random
import time
import tkinter as tk
from ctypes import wintypes
from functools import lru_cache

# ------------------------------------------------------------------ pixel art
W, H, FLOOR = 72, 54, 51          # sprite size in "cat pixels"; feet rest on FLOOR
KEY = "#ff00fe"                   # this colour is see-through
OUT, FUR, LIGHT, SHADE, STRIPE, FAR = (
    "#3b2230", "#f09a45", "#ffbd6b", "#d17a34", "#b85f2a", "#c06f33")
CREAM, CREAM2, PINK, WHITE, EYE, PUPIL = (
    "#fff0d8", "#e8cfae", "#f58a93", "#ffffff", "#7ccf6a", "#22182a")


def ell(px, cx, cy, rx, ry, col):
    for y in range(math.floor(cy - ry), math.ceil(cy + ry) + 1):
        for x in range(math.floor(cx - rx), math.ceil(cx + rx) + 1):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                px[x, y] = col


def limb(px, pts, r0, r1, col, band=None):
    """Thick tapered line through pts. band = stripe colour for tails."""
    segs = [(a, b, math.dist(a, b)) for a, b in zip(pts, pts[1:])]
    total = sum(s[2] for s in segs) or 1
    done = 0
    for (ax, ay), (bx, by), d in segs:
        n = max(1, int(d * 2))
        for i in range(n + 1):
            f = i / n
            u = (done + d * f) / total
            r = r0 + (r1 - r0) * u
            c = band if band and (int(u * 9) % 3 == 2 or u > .9) else col
            ell(px, ax + (bx - ax) * f, ay + (by - ay) * f, r, r, c)
        done += d


def curve(a, b, c, d, n=12):
    out = []
    for i in range(n + 1):
        t = i / n
        k = ((1-t)**3, 3*t*(1-t)**2, 3*t*t*(1-t), t**3)
        out.append(tuple(sum(w * p[j] for w, p in zip(k, (a, b, c, d))) for j in (0, 1)))
    return out


def shade(px):
    src = dict(px)
    for (x, y), c in src.items():
        if c == FUR:
            if (x, y - 2) not in src:
                px[x, y] = LIGHT
            elif (x, y + 2) not in src or (x - 2, y) not in src:
                px[x, y] = SHADE


def stripes(px, xs, depth=6):
    for i, x0 in enumerate(xs):
        for x in (x0, x0 + 1):
            ys = [y for (a, y) in px if a == x]
            if ys:
                top = min(ys)
                for y in range(top, top + depth - (i % 2) * 2 - (x - x0)):
                    if (x, y) in px:
                        px[x, y] = STRIPE


def stamp(base, layer, edge=STRIPE):
    """Put layer over base with a soft outline where they overlap."""
    for x, y in layer:
        for q in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if q not in layer and q in base:
                base[q] = edge
    base.update(layer)


def head(base, cx, cy, eyes="open", mouth="w", look=0, ears="up", face=2):
    cx, cy = round(cx), round(cy)
    h = {}
    for s in (-1, 1):
        if ears == "up":
            tip, root_ = (cx + s * 9, cy - 13), (cx + s * 6, cy - 5)
        else:
            tip, root_ = (cx + s * 9 - 5, cy - 13), (cx + s * 6, cy - 5)   # swept back
        limb(h, [root_, tip], 4, .7, FUR)
    ell(h, cx, cy, 11, 8.6, FUR)
    ell(h, cx, cy + 2, 11.6, 6.4, FUR)
    shade(h)
    for s in (-1, 1):
        if ears == "up":
            limb(h, [(cx + s * 7, cy - 7), (cx + s * 8.5, cy - 10.5)], 1.6, .5, PINK)
        else:
            limb(h, [(cx + s * 7 - 1, cy - 7), (cx + s * 8 - 3, cy - 10.5)], 1.5, .5, PINK)
    for dx, d in ((-3, 3), (0, 5), (3, 3)):               # forehead tabby marks
        for y in range(d):
            h[cx + dx + face // 2, cy - 8 + y] = STRIPE
    for s in (-1, 1):                                     # cheek marks
        for i in range(3):
            h[cx + s * (11 - i), cy + 1] = STRIPE
            h[cx + s * (10 - i), cy + 4] = STRIPE
    fx = cx + face
    ell(h, fx, cy + 4.5, 5, 3.2, CREAM)
    for s in (-1, 1):
        ex = fx + s * 5
        if eyes in ("open", "wide"):
            top = cy - 3 if eyes == "open" else cy - 4
            for y in range(top, cy + 2):
                for x in range(ex - 1, ex + 3) if s < 0 else range(ex - 2, ex + 2):
                    h[x, y] = EYE
            x0 = ex - 1 if s < 0 else ex - 2
            if eyes == "wide":
                for y in range(top + 1, cy + 1):
                    h[x0 + 1, y] = h[x0 + 2, y] = PUPIL
                h[x0 + 1, top + 1] = WHITE
            else:
                p = x0 + 1 + look
                for y in range(top, cy + 2):
                    h[p, y] = h[p + 1, y] = PUPIL
                h[p, top] = WHITE
            for x in range(x0, x0 + 4):
                h[x, top - 1] = OUT
        else:
            shape = {"happy": (1, 0, 0, 1), "shut": (0, 1, 1, 0)}[eyes]
            for i, dy in enumerate(shape):
                h[ex - 2 + i + (s < 0), cy - 1 + dy] = OUT
    for x in (-1, 0, 1):
        h[fx + x, cy + 2] = PINK
    h[fx, cy + 3] = PINK
    if mouth == "open":
        ell(h, fx, cy + 6, 2, 1.6, OUT)
        h[fx, cy + 7] = h[fx - 1, cy + 7] = h[fx + 1, cy + 7] = PINK
    elif mouth == "flat":
        for x in (-2, -1, 0, 1, 2):
            h[fx + x, cy + 5 + (abs(x) == 2)] = OUT
    else:
        for x, y in ((0, 4), (-1, 5), (1, 5), (-2, 5), (2, 5), (-3, 4), (3, 4)):
            h[fx + x, cy + y] = OUT
    stamp(base, h)


def paw(px, x, y):
    ell(px, x + .5, y - 1, 3, 1.8, CREAM)


def side(front, back, tail, hip=(21, 34), sh=(41, 33), hd=(51, 24), arch=0,
         puff=False, **face):
    """Side view. front/back = [(foot dx, lift) near, far]."""
    base = {}

    def leg(px, joint, foot, col, is_back):
        jx, jy = joint
        fx, fy = jx + foot[0], FLOOR - foot[1]
        kx = (jx + fx) / 2 + (-2.5 if is_back else 1)
        limb(px, [(jx, jy), (kx, (jy + fy) / 2 + 1), (fx, fy - 2)],
             4 if is_back else 3.2, 2, col)
        paw(px, fx, fy)

    far = {}
    leg(far, (hip[0] + 4, hip[1] + 3), back[1], FAR, True)
    leg(far, (sh[0] + 3, sh[1] + 3), front[1], FAR, False)
    stamp(base, far)
    t = {}
    limb(t, curve((hip[0] - 5, hip[1] - 2), *tail), 3.4 if puff else 2.4,
         3.2 if puff else 1.7, FUR, STRIPE)
    stamp(base, t)
    b = {}
    mid = ((hip[0] + sh[0]) / 2, (hip[1] + sh[1]) / 2 - arch)
    limb(b, [hip, mid, sh], 8, 7.4, FUR)
    limb(b, [sh, (hd[0] - 3, hd[1] + 3)], 6.5, 5.5, FUR)
    shade(b)
    stripes(b, range(hip[0] - 4, sh[0] - 1, 5), 8)
    for (x, y), c in list(b.items()):
        if c == SHADE and hip[0] < x < sh[0] + 4 and (x, y + 2) not in b:
            b[x, y] = CREAM2
    leg(b, (hip[0], hip[1] + 3), back[0], FUR, True)
    leg(b, (sh[0], sh[1] + 3), front[0], FUR, False)
    stamp(base, b)
    head(base, *hd, **face)
    return base


def pose_walk(f, eyes="open", item=None):
    def foot(p):
        p %= 1
        if p < .5:
            return 5 - 20 * p, 0
        return -5 + 20 * (p - .5), 4 * math.sin((p - .5) * 2 * math.pi)
    p = f / 8
    bob = round(math.sin(p * 4 * math.pi) * .7)
    s = math.sin(p * 2 * math.pi) * 3
    px = side([foot(p), foot(p + .5)], [foot(p + .5), foot(p)],
                ((8, 32), (6, 20), (11 + s, 12)), hip=(21, 34 + bob), sh=(41, 33 + bob),
                hd=(51, 23 + bob), eyes=eyes)
    if item:
        add_item(px, item, 49, 29 + bob)
    return px


def pose_run(f, eyes="open", ears="back"):
    a = f / 6 * 2 * math.pi
    c, s = math.cos(a), math.sin(a)
    up = round(2 * abs(c))
    fr = [(9 * c + 2, max(0, 5 * s) + up), (9 * math.cos(a - .7) + 2, max(0, 5 * math.sin(a - .7)) + up)]
    bk = [(-9 * c, max(0, -5 * s) + up), (-9 * math.cos(a - .7), max(0, -5 * math.sin(a - .7)) + up)]
    return side(fr, bk, ((8, 28), (6, 27 + 3 * s), (3, 22 + 4 * s)),
                hip=(21 - round(c), 35 - up), sh=(41 + round(c), 35 - up),
                hd=(52 + round(c), 28 - up), arch=round(-2 * c), eyes=eyes, ears=ears)


def pose_scared(f):
    j = f % 2
    return side([(2, 0), (4, 0)], [(-1, 0), (1, 0)], ((8 + j, 24), (13, 14), (9 - j, 4)),
                hip=(24, 32), sh=(39, 32), hd=(49 + j, 26), arch=7, puff=True,
                eyes="wide", mouth="open", ears="back")


def pose_stretch(f):
    d = min(f, 3)
    return side([(6 + 2 * d, 0), (8 + 2 * d, 0)], [(0, 0), (2, 0)],
                ((9, 26), (6, 16), (12, 8)), hip=(21, 32), sh=(38, 34 + 2 * d),
                hd=(50, 26 + 3 * d), eyes="shut", mouth="open" if d == 3 else "w")


def pose_crouch(f, eyes="wide", mouth="w"):
    w = (-1, 0, 1, 0)[f % 4]
    return side([(5, 0), (8, 0)], [(-1, 0), (3, 0)], ((8, 38), (5, 34), (5 + w * 2, 28)),
                hip=(21 + w, 37), sh=(39, 41), hd=(51, 35), eyes=eyes, mouth=mouth)


def pose_eat(f):
    b = side([(1, 0), (4, 0)], [(0, 0), (3, 0)], ((8, 32), (5, 22), (10 + f % 4, 14)),
             hip=(18, 34), sh=(35, 36), hd=(46, 34 + (f % 2) * 2), eyes="shut")
    bowl = {}
    for i in range(6):
        for x in range(46 + i // 2, 65 - i // 2):
            bowl[x, FLOOR - 5 + i] = "#5b8def" if i else "#8fb4ff"
    for x in range(48, 63):
        bowl[x, FLOOR - 6] = "#8a5a3c" if x % 3 else "#a8744f"
    stamp(b, bowl, OUT)
    return b


def pose_sit(f, eyes="open", look=0, groom=False, mouth="w"):
    base, t, b = {}, {}, {}
    s = math.sin(f / 8 * 2 * math.pi)
    limb(t, curve((29, 47), (16, 51), (12, 44), (14 + 3 * s, 34 - s)), 2.5, 1.8, FUR, STRIPE)
    stamp(base, t)
    limb(b, [(37, 30), (36, 41)], 7.5, 10.5, FUR)
    shade(b)
    for y in (35, 39, 43):                                # flank stripes
        for i in range(4):
            for x in (26 + i, 46 - i):
                if (x, y + i // 2) in b:
                    b[x, y + i // 2] = STRIPE
    ell(b, 37, 34, 4.6, 6.5, CREAM)
    stamp(base, b)
    for x in (28, 45):
        hl = {}
        ell(hl, x, 45, 4.5, 5, FUR)
        shade(hl)
        paw(hl, x, FLOOR)
        stamp(base, hl)
    for i, x in enumerate((33, 40)):
        if groom and i:
            continue
        leg = {}
        limb(leg, [(x, 38), (x, 48)], 2.8, 2.3, FUR)
        paw(leg, x, FLOOR)
        stamp(base, leg)
    dip = (f % 2) if groom else 0
    head(base, 37, 21 + dip, eyes="shut" if groom else eyes, look=look, face=1,
         mouth="open" if groom and f % 2 else mouth)
    if groom:
        arm = {}
        limb(arm, [(44, 38), (49, 33), (44, 28 - 2 * dip)], 2.8, 2.4, FUR)
        ell(arm, 43, 27 - 2 * dip, 3, 2.6, CREAM)
        stamp(base, arm)
    return base


def pose_loaf(f, eyes="open", look=0):
    base, b = {}, {}
    br = (0, 0, 1, 1)[f % 4]
    limb(b, [(24, 42), (42, 42)], 9 + br * .5, 8.5, FUR)
    ell(b, 33, 45, 20, 6, FUR)
    b = {k: c for k, c in b.items() if k[1] <= FLOOR}
    shade(b)
    stripes(b, range(18, 38, 5), 8)
    for x in (43, 49):
        paw(b, x, FLOOR)
    stamp(base, b)
    t = {}
    limb(t, curve((14, 46), (12, 52), (24, 49), (33, 49)), 2.3, 1.8, FUR, STRIPE)
    stamp(base, t)
    head(base, 47, 33 - br, eyes=eyes, look=look)
    return base


def pose_sleep(f):
    base, b, t = {}, {}, {}
    br = (0, 1, 2, 1)[f % 4]
    ell(b, 33, 42 - br / 2, 20, 9.5 + br / 2, FUR)
    b = {k: c for k, c in b.items() if k[1] <= FLOOR}
    shade(b)
    stripes(b, range(18, 40, 5), 8)
    stamp(base, b)
    head(base, 46, 42, eyes="shut")
    limb(t, curve((14, 45), (14, 54), (30, 49), (39, 49)), 2.6, 2, FUR, STRIPE)
    stamp(base, t)
    return base


def pose_held(f, eyes="wide"):
    base, t, b = {}, {}, {}
    s = math.sin(f / 8 * 2 * math.pi) * 2
    limb(t, curve((36, 43), (44, 49), (50 + s, 46), (50 + s * 2, 38)), 2.4, 1.7, FUR, STRIPE)
    stamp(base, t)
    limb(b, [(36, 25), (36 + s / 3, 41)], 6.5, 7.5, FUR)
    shade(b)
    ell(b, 36, 34, 4, 8, CREAM)
    stamp(base, b)
    for x, y, k in ((29, 28, -3), (43, 28, 3), (32, 43, -1), (40, 43, 1)):
        leg = {}
        limb(leg, [(x, y), (x + k + s / 2, y + 6)], 2.8, 2.3, FUR)
        ell(leg, x + k + s / 2, y + 7, 2.6, 2, CREAM)
        stamp(base, leg)
    head(base, 36, 16, eyes=eyes, mouth="flat", face=0)
    return base


def pose_push(f, eyes="open"):
    """Batting something off a ledge. f: 0 paw down, 1 raised, 2 out."""
    reach = [(2, 0), (9, 9), (17, 8)][f]
    return side([reach, (2, 0)], [(-1, 0), (2, 0)], ((8, 30), (6, 20), (12 - f, 12)), eyes=eyes)


def pose_peek(f, eyes="open", look=0):
    """Head and paws over a ledge at FLOOR. f = how far it has risen (0-26)."""
    px = {}
    cy = FLOOR + 14 - f
    limb(px, [(36, cy + 6), (36, FLOOR + 14)], 8, 9, FUR)
    head(px, 36, cy, eyes=eyes, look=look, face=0)
    if f > 10:
        for x in (22, 50):
            p = {}
            ell(p, x, FLOOR - 1, 3.6, 2.6, CREAM)
            stamp(px, p)
    return {k: c for k, c in px.items() if k[1] <= FLOOR}


def pose_box(f, eyes="open", look=0):
    px, b = {}, {}
    limb(px, [(36, 32), (36, 42)], 7, 9, FUR)
    head(px, 36, 26 + (f % 2), eyes=eyes, look=look, face=0)
    for y in range(36, FLOOR + 1):
        for x in range(17, 56):
            b[x, y] = "#c99a62" if y > 37 else "#e0b67e"
    for y in range(38, FLOOR + 1):
        for x in (34, 35, 36, 37):
            b[x, y] = "#dcc08e"
    for i in range(7):                                    # open flaps
        for w in range(3):
            b[16 - i, 36 + i // 2 + w] = b[56 + i, 36 + i // 2 + w] = "#b18450"
    stamp(px, b, OUT)
    return px


INK = {"o": OUT, "w": WHITE, "b": "#5b8def", "B": "#3f69bd", "r": "#ff3030", "R": "#ff9a9a",
       "y": "#ffd34d", "p": "#c86bff", "P": "#8f3fd0", "g": "#9aa3b5", "G": "#6f778a",
       "l": "#dff3ff", "a": "#69b8f0", "A": "#3f8fd0", "k": PINK, "h": "#8a6a4a", "H": "#6a4d34", "c": "#b98a6a"}
ART = {
    "cup": ("oooooooo..", "owbbbbBooo", "owbbbbBo.o", "owbbbbBo.o", "owbbbbBooo",
            "owbbbbBo..", "obbbbBBo..", ".oooooo..."),
    "shards": ("....o.......", "o..obo...oo.", "bo.obBo.obBo", "obooooooobbo"),
    "bug0": ("pp.o.o.pp", "pyp.o.pyp", "ppppoPPPP", ".ppPoPPP.", ".pP.o.PP.", "....o...."),
    "bug1": ("...o.o...", "..p.o.p..", "..ppoPP..", "..pPoPP..", "...PoP...", "....o...."),
    "laser": (".RR.", "RrrR", "RrrR", ".RR."),
    "fish": ("...oooo...oo", ".oobbbboo.bo", "obwbbbbbbobo", "obobbBbbbbbo", ".oobbbboo.bo",
             "...oooo...oo"),
    "mouse": (".oo.......", "okko.ooo..", "oogggggGo.", "ogoggggGGo", "kggggggGGokk",
              ".oooooooo..k"),
    "hairball": ("..h.hh.h", ".hHhhHh.", "hhHhHhhH", ".hHhHHhh", "hHhhHhh."),
    "glass": ("ooooooooooo", "ollllllllwo", "ollllllllwo", "olaaaaaaalo", "oawaaaaaaAo",
              "oawaaaaaaAo", ".oawaaaaAo.", ".oawaaaaAo.", ".oaaaaaaAo.", ".oaaaaaaAo.",
              "..oaaaaAo..", "..oAAAAAo..", "..ooooooo.."),
    "paw": ("c.c.c", "c.c.c", ".....", ".ccc.", "ccccc", ".c.c."),
}


def art_rows(name, flip=False):
    rows = ART[name]
    wide = max(map(len, rows))
    out = [[INK.get(ch, KEY) for ch in r.ljust(wide, ".")] for r in rows]
    return [r[::-1] for r in out] if flip else out


def add_item(px, name, x0, y0):
    for j, r in enumerate(ART[name]):
        for i, ch in enumerate(r):
            if ch != ".":
                px[x0 + i, y0 + j] = INK[ch]


POSES = {n[5:]: fn for n, fn in list(globals().items()) if n.startswith("pose_")}


@lru_cache(None)
def sprite(name, frame, flip, rot=0, opts=()):
    """Sprite as rows of colours, outlined, mirrored, turned rot quarter turns left."""
    px = POSES[name](frame, **dict(opts))
    edge = {q for x, y in px for q in ((x+1, y), (x-1, y), (x, y+1), (x, y-1))} - set(px)
    px.update((q, OUT) for q in edge)
    rows = [[px.get((x, y), KEY) for x in range(W)] for y in range(H)]
    if flip:
        rows = [r[::-1] for r in rows]
    for _ in range(rot):
        rows = [list(r) for r in zip(*rows)][::-1]
    return rows


HEART = ("0110110", "1111111", "1111111", "0111110", "0011100", "0001000")

# ------------------------------------------------------------------ the screen
u32, dwm = ctypes.windll.user32, ctypes.windll.dwmapi
HWND, DWORD, RECT = wintypes.HWND, wintypes.DWORD, wintypes.RECT
ENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, HWND, wintypes.LPARAM)
MONENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC,
                             ctypes.POINTER(RECT), wintypes.LPARAM)


class MONITORINFO(ctypes.Structure):
    _fields_ = [("size", DWORD), ("full", RECT), ("work", RECT), ("flags", DWORD)]


u32.EnumWindows.argtypes = [ENUM, wintypes.LPARAM]
u32.EnumDisplayMonitors.argtypes = [wintypes.HDC, ctypes.POINTER(RECT), MONENUM, wintypes.LPARAM]
u32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(MONITORINFO)]
for _f in (u32.IsWindowVisible, u32.IsIconic, u32.GetWindowTextLengthW):
    _f.argtypes = [HWND]
u32.GetWindowThreadProcessId.argtypes = [HWND, ctypes.POINTER(DWORD)]
u32.GetClassNameW.argtypes = [HWND, wintypes.LPWSTR, ctypes.c_int]
u32.GetForegroundWindow.restype = HWND
u32.GetAncestor.argtypes, u32.GetAncestor.restype = [HWND, wintypes.UINT], HWND
u32.GetWindowLongW.argtypes = [HWND, ctypes.c_int]
u32.SetWindowLongW.argtypes = [HWND, ctypes.c_int, ctypes.c_long]
u32.SetWindowPos.argtypes = [HWND, HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
dwm.DwmGetWindowAttribute.argtypes = [HWND, DWORD, ctypes.c_void_p, DWORD]
SHELL = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}


def box(r):
    return r.left, r.top, r.right, r.bottom


def monitors():
    """[(full rect, work rect)] for each screen."""
    out = []

    def cb(h, *_):
        i = MONITORINFO(size=ctypes.sizeof(MONITORINFO))
        u32.GetMonitorInfoW(h, ctypes.byref(i))
        out.append((box(i.full), box(i.work)))
        return True
    u32.EnumDisplayMonitors(None, None, MONENUM(cb), 0)
    return out


def class_of(h):
    b = ctypes.create_unicode_buffer(64)
    u32.GetClassNameW(h, b, 64)
    return b.value


def window_rect(h):
    """Visible frame of a window, or None if it is hidden, minimized or gone."""
    if not u32.IsWindowVisible(h) or u32.IsIconic(h):
        return None
    cloaked, r = DWORD(), RECT()
    dwm.DwmGetWindowAttribute(h, 14, ctypes.byref(cloaked), 4)
    if cloaked.value or dwm.DwmGetWindowAttribute(h, 9, ctypes.byref(r), ctypes.sizeof(r)):
        return None
    return box(r)


def open_windows():
    """[(handle, rect)] front to back. Only positions are used, never contents."""
    out, me = [], os.getpid()

    def cb(h, _):
        if u32.IsWindowVisible(h) and u32.GetWindowTextLengthW(h):
            pid = DWORD()
            u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
            if pid.value != me and class_of(h) not in SHELL:
                r = window_rect(h)
                if r and r[2] - r[0] > 40 and r[3] - r[1] > 40:
                    out.append((h, r))
        return True
    u32.EnumWindows(ENUM(cb), 0)
    return out


def fullscreen_app():
    """True for full-screen video/games, but not for an ordinary maximized window."""
    h = u32.GetForegroundWindow()
    if not h or class_of(h) in SHELL:
        return False
    pid = DWORD()
    u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
    r = window_rect(h)
    if pid.value == os.getpid() or not r or u32.GetWindowLongW(h, -16) & 0x40000:
        return False                                      # has a resize frame
    return any(r[0] <= m[0] and r[1] <= m[1] and r[2] >= m[2] and r[3] >= m[3]
               for m, _ in monitors())


def ex_style(win, bits):
    win.update_idletasks()
    h = u32.GetAncestor(win.winfo_id(), 2)
    u32.SetWindowLongW(h, -20, u32.GetWindowLongW(h, -20) | bits)
    return h


NOACTIVATE, CLICK_THROUGH = 0x08000000, 0x08000020
AWAY = -9000                                              # parking spot off-screen

# ------------------------------------------------------------------ reminders
SAVE = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "DesktopCat", "settings.json")
MIN = 60


class LASTINPUT(ctypes.Structure):
    _fields_ = [("size", wintypes.UINT), ("tick", DWORD)]


def idle_seconds():
    """Time since the last key or mouse use. Says nothing about what was pressed."""
    i = LASTINPUT(size=ctypes.sizeof(LASTINPUT))
    u32.GetLastInputInfo(ctypes.byref(i))
    return ((ctypes.windll.kernel32.GetTickCount() - i.tick) & 0xFFFFFFFF) / 1000


class Care:
    """Decides when to remind. Knows nothing about drawing, so it is easy to test."""
    GAP = 20 * MIN                # never two reminders closer than this
    AWAY, BREAK = 3 * MIN, 5 * MIN
    PAUSE, PATIENCE = 10, 10 * MIN   # wait for a lull this long, for at most this long
    RETRY, CHECK, NIGHT = 30 * MIN, 120 * MIN, 60 * MIN

    def __init__(self, now):
        self.opts = {"water": True, "break": True, "check": True,
                     "water_min": 60, "break_min": 50}
        self.day, self.screen, self.glasses = self.today(now), 0.0, 0
        self.load()
        self.last = self.last_reminder = self.last_check = now
        self.last_night = -1e12
        self.sitting = self.water_t = 0.0
        self.break_at = self.opts["break_min"] * MIN
        self.retry = self.waiting = None
        self.missed, self.away = 0, False
        self.extra = None                                 # small talk to add to a visit

    @staticmethod
    def today(now):
        return time.strftime("%Y-%m-%d", time.localtime(now))

    def load(self):
        try:
            with open(SAVE, encoding="utf8") as f:
                d = json.load(f)
            for k, v in self.opts.items():
                new = d["opts"].get(k)
                if type(new) is type(v) and (type(v) is bool or 5 <= new <= 600):
                    self.opts[k] = new
            if d["day"] == self.day:
                self.screen, self.glasses = float(d["screen"]), int(d["glasses"])
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass                                          # first run or damaged file

    def save(self):
        try:
            os.makedirs(os.path.dirname(SAVE), exist_ok=True)
            with open(SAVE + ".tmp", "w", encoding="utf8") as f:
                json.dump({"opts": self.opts, "day": self.day, "screen": round(self.screen),
                           "glasses": self.glasses}, f)
            os.replace(SAVE + ".tmp", SAVE)
        except OSError:
            pass

    def set(self, key, value):
        self.opts[key] = value
        if key == "break_min":
            self.break_at = value * MIN
        self.save()

    def drank(self):
        self.glasses += 1
        self.water_t, self.retry, self.missed = 0.0, None, 0
        self.save()

    def ignored(self, now):
        self.missed += 1
        self.retry = now + self.RETRY if self.missed == 1 else None
        if self.missed > 1:
            self.missed = 0

    def due(self, now):
        o, hour = self.opts, time.localtime(now).tm_hour
        out = set()
        if o["water"] and (self.water_t >= o["water_min"] * MIN
                           or self.retry is not None and now >= self.retry):
            out.add("water")
        if o["break"] and self.sitting >= self.break_at:
            out.add("break")
        if o["check"]:
            if (hour >= 23 or hour < 5) and now - self.last_night >= self.NIGHT:
                out.add("night")
            if now - self.last_check >= self.CHECK:
                out.add("check")
        return out

    def beat(self, now, idle, blocked):
        """Call about once a second. Returns a reminder to give now, or None."""
        dt, self.last = max(0, now - self.last), now
        if self.today(now) != self.day:
            self.day, self.screen, self.glasses = self.today(now), 0.0, 0
        asleep = dt > MIN                                 # laptop was suspended
        if idle < self.AWAY and not asleep:
            self.screen += dt
            self.sitting += dt
            self.water_t += dt
        if idle >= self.BREAK or dt >= self.BREAK:
            self.sitting, self.break_at = 0.0, self.opts["break_min"] * MIN
            self.away, self.waiting = True, None
        if self.away and idle < 5:
            self.away = False
            return None if blocked else "back"
        due = self.due(now)
        if not due or blocked or idle >= self.AWAY or now - self.last_reminder < self.GAP:
            self.waiting = None
            return None
        if self.waiting is None:
            self.waiting = now
        if idle < self.PAUSE and now - self.waiting < self.PATIENCE:
            return None
        # one visit covers everything due, and anything that would be due soon
        self.last_reminder, self.waiting = now, None
        o = self.opts
        if o["water"] and self.water_t >= o["water_min"] * MIN - min(self.GAP, o["water_min"] * 20):
            due.add("water")
        if o["break"] and self.sitting >= self.break_at - min(self.GAP, o["break_min"] * 20):
            due.add("break")
        talk = next((k for k in ("night", "check") if k in due), None)
        if talk == "night":
            self.last_night = self.last_check = now
        elif talk == "check":
            self.last_check = now
        self.extra = talk if due & {"water", "break"} else None
        if "break" in due:
            self.break_at = self.sitting + o["break_min"] * MIN
        if "water" in due:
            self.water_t, self.retry = 0.0, None
            return "both" if "break" in due else "water"
        return "break" if "break" in due else talk


# ------------------------------------------------------------------ behaviour
FPS = 30
CALM = {"sit", "loaf", "sleep", "groom", "stretch", "walk", "pet", "box", "offer", "doze", "note"}
SAY = {
    "scared": ["MROW!!", "!!!", "HISS!", "nope nope"],
    "pet": ["purrrr", "prrrt~", "more."],
    "held": ["put me down", "excuse me??", "rude."],
    "bored": ["meow?", "hello??", "pay attention", "meow."],
    "judge": ["i saw that", "still working?", "nice typo", "you need a nap", "hm. no.",
              "42 tabs. really?", "is this your job?", "i'm the boss here"],
    "night": ["go to bed", "it's so late", "sleep. now.", "humans need sleep"],
    "eat": ["nom nom", "finally."],
    "caught": ["got it!", "mine!"],
    "missed": ["i meant to", "wasn't trying"],
    "moved": ["HEY!", "i was standing there", "whoa!"],
    "slip": ["uh oh", "no no no", "whoa!"],
    "duck": ["eep!", "you saw nothing"],
    "peek": ["psst", "boo", "i see you", "..."],
    "cup": ["oops.", "gravity works", "it was like that"],
    "zoom": ["ZOOM", "3AM ENERGY", "NYOOOM"],
    "tail": ["who is that", "come here, tail"],
    "dizzy": ["@_@", "the room spins"],
    "box": ["if i fits, i sits", "my house now", "occupied"],
    "gift": ["for you.", "i made this", "a present"],
    "thanks": ["you're welcome", "i know, i'm great"],
    "ungrateful": ["ungrateful.", "fine. mine then"],
    "sneeze": ["ACHOO!"],
    "after": ["excuse me", "...bless me"],
    "hork": ["hork", "hrk... hrk..."],
    "hairball": ["better.", "that's yours now"],
    "doze": ["so... sleepy..."],
    "steal": ["my mouse!", "yoink"],
    "water": ["water? click the glass", "drink up, human", "hydrate with me"],
    "both": ["water, then a stretch?", "drink, then 5 min off?"],
    "break": ["5 minute break?", "stretch with me", "rest your eyes a bit"],
    "check": ["how's it going?", "unclench your jaw", "eaten yet?", "shoulders down"],
    "back": ["welcome back!", "you're back!"],
    "drank": ["good human", "glug glug", "proud of you"],
    "glad": ["good. carry on", "purrrr", "ok good"],
    "drop": ["ok you can have it", "ptoo"],
}
TRICKS = {
    "jump": "Jump onto a window", "climb": "Climb the wall", "hide": "Hide and peek",
    "cup": "Knock a cup over", "zoom": "Zoomies", "butterfly": "Chase a butterfly",
    "laser": "Chase a laser dot", "tail": "Chase its tail", "boxy": "Sit in a box",
    "gift": "Bring me a gift", "sneeze": "Sneeze", "hairball": "Hairball",
    "doze": "Fall asleep walking",
}
NEEDS_FLOOR = {"visit", "corner", "climb", "hide", "zoom", "butterfly", "laser", "gift"}


class Prop:
    """A small click-through picture on the screen. Reused, not recreated."""

    def __init__(self, pet, on_click=None):
        self.pet, self.free = pet, True
        self.win = w = tk.Toplevel(pet.root)
        w.geometry(f"+{AWAY}+0")
        w.overrideredirect(True)
        w.attributes("-topmost", True, "-transparentcolor", KEY)
        self.label = tk.Label(w, bg=KEY, bd=0, highlightthickness=0)
        self.label.pack()
        ex_style(w, NOACTIVATE if on_click else CLICK_THROUGH)
        if on_click:
            self.label.config(cursor="hand2")
            self.label.bind("<Button-1>", lambda e: on_click())

    def show(self, kind, x, y, life=0.0, flip=False, fade=False):
        self.free, self.kind, self.x, self.y = False, kind, x, y
        self.life = self.full = int(life * FPS) or 10**9
        self.fade, self.falling, self.vy, self.flip = fade, False, 0.0, flip
        self.win.attributes("-alpha", 1.0)
        self.picture(kind)
        self.place()
        return self

    def picture(self, kind):
        self.img = self.pet.art(kind, self.flip)
        self.label.config(image=self.img)

    def place(self):                                      # x, y = bottom centre
        w, h = self.img.width(), self.img.height()
        self.win.geometry(f"{w}x{h}+{round(self.x - w / 2)}+{round(self.y - h)}")

    def hide(self):
        self.free = True
        self.win.geometry(f"+{AWAY}+0")

    def step(self):
        self.life -= 1
        if self.life <= 0:
            return self.hide()
        if self.fade and self.life % 5 == 0:
            self.win.attributes("-alpha", max(.05, self.life / self.full))
        if self.falling:
            self.vy += self.pet.G
            self.y += self.vy
            floor = self.pet.floor_y(self.x, self.y - self.vy)
            if self.y >= floor:
                self.y, self.falling = floor, False
                self.picture("shards")
                self.life = self.full = 4 * FPS
                self.fade = True
            self.place()


class Pet:
    def __init__(self):
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
        self.root = r = tk.Tk()
        r.title("cat")
        r.overrideredirect(True)
        r.attributes("-topmost", True, "-transparentcolor", KEY)
        self.S = S = max(2, round(r.winfo_screenheight() / 400))
        self.G = .55 * S
        self.size = (W + 4) * S
        self.c = tk.Canvas(r, width=self.size, height=self.size, bg=KEY,
                           highlightthickness=0, cursor="hand2")
        self.c.pack()
        self.item = self.c.create_image(0, 0, anchor="nw")
        self.hwnd = ex_style(r, NOACTIVATE)

        self.bub = b = tk.Toplevel(r)
        b.geometry(f"+{AWAY}+0")
        b.overrideredirect(True)
        b.attributes("-topmost", True)
        self.words = tk.Label(b, bg=WHITE, fg=OUT, font=("Consolas", -6 * S, "bold"),
                              padx=2 * S, pady=S // 2, highlightthickness=max(2, S // 2),
                              highlightbackground=OUT)
        self.words.pack()
        ex_style(b, CLICK_THROUGH)

        self.images, self.arts, self.parts, self.props = {}, {}, [], []
        self.n, self.bubble_until, self.blink = 0, 0, 60
        self.press, self.stroke, self.last_ptr = None, 0.0, (0, 0)
        self.mood, self.energy = 80.0, 80.0
        self.dir, self.rot = 1, 0
        self.vx = self.vy = 0.0
        self.air = self.hidden = False
        self.perch, self.perch_rect = None, None          # window we are standing on
        self.through = False                              # falling past the windows
        self.queue = self.toy = self.cup = self.gift = None
        self.playing = self.peeks = self.rise = 0
        self.muddy = self.caught = False
        self.may_steal = tk.BooleanVar(r, False)
        self.quiet = tk.BooleanVar(r, False)
        self.focus = tk.BooleanVar(r, False)
        self.focus_until = 0
        self.care = Care(time.time())
        self.glass = Prop(self, self.drank)
        self.news = None                                  # reminder waiting to be given
        self.visit, self.water_open, self.friendly = None, False, 0
        self.idle = idle_seconds
        self.look_around()
        m = self.mons[0][1]
        self.x = float(m[0] + (m[2] - m[0]) // 3)
        self.y = float(m[3])
        self.go("sit", 3)

        self.c.bind("<ButtonPress-1>", self.on_press)
        self.c.bind("<B1-Motion>", self.on_drag)
        self.c.bind("<ButtonRelease-1>", self.on_release)
        self.c.bind("<Motion>", self.on_stroke)
        self.menu = m = tk.Menu(r, tearoff=0)
        m.add_command(label="Feed", command=lambda: self.ask("eat"))
        m.add_command(label="Play (chase my mouse)", command=lambda: self.ask("play"))
        m.add_command(label="Nap", command=lambda: self.ask("nap"))
        t = tk.Menu(m, tearoff=0)
        for k, label in TRICKS.items():
            t.add_command(label=label, command=lambda k=k: self.ask(k))
        m.add_cascade(label="Tricks", menu=t)
        m.add_separator()
        self.add_reminder_menu(m)
        m.add_checkbutton(label="Focus for 1 hour", variable=self.focus, command=self.set_focus)
        m.add_checkbutton(label="Allowed to steal my cursor", variable=self.may_steal)
        m.add_checkbutton(label="Quiet mode", variable=self.quiet)
        m.add_separator()
        m.add_command(label="Quit", command=self.quit)
        self.c.bind("<Button-3>", lambda e: m.tk_popup(e.x_root, e.y_root))

    def add_reminder_menu(self, m):
        o, r = self.care.opts, self.root
        t = tk.Menu(m, tearoff=0)
        self.opt_vars = {}
        for k, label in (("water", "Remind me to drink water"), ("break", "Remind me to take breaks"),
                         ("check", "Check on me")):
            v = self.opt_vars[k] = tk.BooleanVar(r, o[k])
            t.add_checkbutton(label=label, variable=v,
                              command=lambda k=k, v=v: self.care.set(k, v.get()))
        for k, label, times in (("water_min", "Water every", (30, 60, 90)),
                                ("break_min", "Breaks every", (30, 50, 90))):
            v = self.opt_vars[k] = tk.IntVar(r, o[k])
            t.add_separator()
            for n in times:
                t.add_radiobutton(label=f"{label} {n} minutes", variable=v, value=n,
                                  command=lambda k=k, n=n: self.care.set(k, n))
        m.add_cascade(label="Reminders", menu=t)
        m.insert_command(0, label="", state="disabled")
        m.insert_separator(1)
        m.config(postcommand=lambda: m.entryconfig(0, label=self.today_text()))

    def today_text(self):
        mins, g = int(self.care.screen // 60), self.care.glasses
        spent = f"{mins // 60} h {mins % 60} min" if mins >= 60 else f"{mins} min"
        return f"Today: {spent} on screen, {g} glass{'' if g == 1 else 'es'} of water"

    def quit(self):
        self.care.save()
        self.root.destroy()

    # -- where things are
    def pointer(self):
        return self.root.winfo_pointerxy()

    def move_pointer(self, x, y):
        u32.SetCursorPos(int(x), int(y))

    def look_around(self):
        self.mons = monitors() or [((0, 0, 1280, 720),) * 2]
        self.left = min(w[0] for _, w in self.mons)
        self.right = max(w[2] for _, w in self.mons)
        self.ledges = self.find_ledges(open_windows())

    def find_ledges(self, wins):
        """Visible stretches of window top edges with room for a cat: (y, x1, x2, hwnd)."""
        S, out = self.S, []
        for i, (h, (l, t, r, b)) in enumerate(wins):
            free = [(max(l, self.left), min(r, self.right))]
            for _, (a, c, d, e) in wins[:i]:
                if c < t + 4 and e > t - 12 * S:
                    free = [p for x1, x2 in free for p in ((x1, min(x2, a)), (max(x1, d), x2))
                            if p[1] > p[0]]
            for x1, x2 in free:
                m = self.monitor((x1 + x2) / 2, t)[1]
                if x2 - x1 > 50 * S and m[1] + 48 * S < t < m[3] - 25 * S:
                    out.append((t, x1, x2, h))
        return out

    def monitor(self, x, y):
        def far(m):
            l, t, r, b = m[1]
            return max(l - x, 0, x - r + 1), max(t - y, 0, y - b)
        return min(self.mons, key=far)

    def floor_y(self, x, y):
        return self.monitor(x, y - 1)[1][3]

    def ledge(self):
        for s in self.ledges:
            if s[3] == self.perch and s[1] <= self.x <= s[2] and abs(s[0] - self.y) < 4:
                return s
        return None

    def centre(self):
        d = 25 * self.S
        dx, dy = ((0, -d), (-d, 0), (0, d), (d, 0))[self.rot]
        return self.x + dx, self.y + dy

    # -- helpers
    def muted(self):
        return self.quiet.get() or self.focus.get()

    def go(self, state, secs=0.0):
        self.state, self.t, self.dur = state, 0, int(secs * FPS)
        if state not in ("climb", "peek"):
            self.rot = 0

    def say(self, key, secs=1.8):
        if self.muted() and key not in ("scared", "held", "pet", "eat", "drank"):
            return
        self.words.config(text=random.choice(SAY[key]))
        self.bub.update_idletasks()
        self.bubble_until = self.n + int(secs * FPS)

    def art(self, kind, flip=False):
        if (kind, flip) not in self.arts:
            self.arts[kind, flip] = self.make_image(art_rows(kind, flip))
        return self.arts[kind, flip]

    def make_image(self, rows):
        img = tk.PhotoImage(master=self.root, width=len(rows[0]), height=len(rows))
        img.put(" ".join("{" + " ".join(r) + "}" for r in rows))
        return img.zoom(self.S)

    def prop(self, *a, **k):
        for p in self.props:
            if p.free:
                return p.show(*a, **k)
        self.props.append(Prop(self))
        return self.props[-1].show(*a, **k)

    def clear_toys(self):
        if self.water_open:                               # interrupted before drinking
            self.water_open = False
            self.care.ignored(time.time())
        self.glass.hide()
        for name in ("toy", "cup", "gift"):
            p = getattr(self, name)
            if p and not p.free and not p.falling:
                p.hide()
            setattr(self, name, None)
        self.playing = 0

    def spawn(self, kind):
        s, z = self.S, self.size
        tag = f"p{self.n}_{random.random()}"
        if kind == "heart":
            x, y, u = z / 2 + random.randint(-14, 14) * s, 34 * s, max(1, s * 2 // 3)
            for j, row in enumerate(HEART):
                for i, v in enumerate(row):
                    if v == "1":
                        self.c.create_rectangle(x+i*u, y+j*u, x+i*u+u, y+j*u+u,
                                                fill="#ff5c7a", outline="", tags=tag)
        else:
            self.c.create_text(z * (.72 if self.dir > 0 else .28), 46 * s, text="z",
                               fill="#6f8fd8", tags=tag,
                               font=("Consolas", -random.choice((6, 8, 10)) * s, "bold"))
        self.parts.append([tag, 40])

    def launch(self, vx, vy):
        self.vx, self.vy, self.air = vx, vy, True
        self.perch = None

    def leap_to(self, tx, ty, extra=22):
        """Ballistic jump that comes down on (tx, ty)."""
        rise = max(self.y - ty, 0) + extra * self.S
        up = math.sqrt(2 * rise / self.G)
        down = math.sqrt(2 * max(rise - (self.y - ty), 1) / self.G)
        vx = (tx - self.x) / (up + down)
        cap = 15 * self.S
        self.launch(max(-cap, min(cap, vx)), -self.G * up)
        self.dir = 1 if tx >= self.x else -1

    # -- touch
    def on_press(self, e):
        self.press = (e.x_root, e.y_root)

    def on_drag(self, e):
        if self.press and self.state not in ("held", "peek", "wait") \
                and math.dist(self.press, (e.x_root, e.y_root)) > 8:
            self.clear_toys()
            self.queue = self.perch = None
            self.air = self.through = False
            self.go("held")
            self.say("held")
            self.vx = self.vy = 0

    def on_release(self, e):
        if self.state == "held":
            cap = 15 * self.S
            self.launch(max(-cap, min(cap, self.vx)), max(-cap, min(cap, self.vy)))
            self.go("fall")
        elif self.press:
            if self.state == "peek":
                self.duck()
            elif self.state == "climb":
                self.slip()
            elif self.state in ("visit", "serve"):        # it is being helpful: no scare
                self.spawn("heart")
            elif self.n < self.friendly and not self.air:
                self.friendly = 0
                self.say("glad")
                self.go("pet", 2)
            elif self.state != "wait":
                self.scare(e.x_root)
        self.press = None

    def scare(self, from_x):
        self.clear_toys()
        self.queue = None
        self.mood = max(0, self.mood - 4)
        self.dir = 1 if self.x >= from_x else -1
        room = self.right - self.x if self.dir > 0 else self.x - self.left
        if room < 110 * self.S:                           # cornered: bolt the other way
            self.dir = -self.dir
        self.say("scared", 1)
        if self.air:
            return self.go("fall")
        self.go("scared", .45)
        self.launch(0, -4.0 * self.S)

    def on_stroke(self, e):
        p = (e.x_root, e.y_root)
        step = math.dist(p, self.last_ptr)
        self.last_ptr = p
        if self.press or self.air or self.state not in CALM or step > 150:
            return
        self.stroke += step
        if self.stroke > 70 * self.S:
            self.stroke = 0
            self.mood = min(100, self.mood + 6)
            if self.state == "offer":
                self.say("thanks", 2.5)
                self.gift.life, self.gift.full, self.gift.fade = 3 * FPS, 3 * FPS, True
                self.gift = None
            elif self.state != "pet":
                self.say("pet")
            self.go("pet", 2)

    # -- looking after you
    def care_beat(self):
        now = time.time()
        if self.focus.get() and now >= self.focus_until:
            self.focus.set(False)
        blocked = self.hidden or self.muted()
        news = self.care.beat(now, self.idle(), blocked)
        if news and not (news == "back" and self.news):
            self.news = news
        if self.n % (FPS * 60) == 0:
            self.care.save()
        if self.news and not blocked and not self.air and not self.press \
                and self.state in CALM | {"run", "flee"}:
            news, self.news = self.news, None
            self.deliver(news)

    def deliver(self, kind):
        if kind == "back":
            self.say("back", 3)
            self.friendly = self.n + 8 * FPS
            return self.go("note", 4)
        self.clear_toys()
        self.queue, self.visit = None, kind
        self.water_open = kind in ("water", "both")
        self.start("visit")

    def set_focus(self):
        self.news = None if self.news == "back" else self.news
        if self.focus.get():
            self.focus_until = time.time() + 3600
            self.ask("corner")

    def start_visit(self):
        """Walk to a clear bit of floor, well away from the mouse."""
        px = self.pointer()[0]
        l, _, r, _ = self.monitor(self.x, self.y - 1)[1]
        spots = [l + (r - l) * f for f in (.12, .3, .5, .7, .88)]
        clear = [s for s in spots if abs(s - px) > 110 * self.S] or [max(spots, key=lambda s: abs(s - px))]
        self.spot = min(clear, key=lambda s: abs(s - self.x))
        self.go("visit", 20)

    def do_visit(self, over):
        S, gap = self.S, self.spot - self.x
        if abs(gap) > 3 * S and not over:
            self.dir = 1 if gap > 0 else -1
            self.x += self.dir * min(1.4 * S, abs(gap))
            return
        self.friendly = self.n + 12 * FPS
        self.say(self.visit, 7)
        if self.water_open:
            self.dir = 1 if self.x < (self.left + self.right) / 2 else -1
            self.glass.show("glass", self.x + self.dir * 26 * S, self.y)
            self.go("serve", 30)
        else:
            self.go("rest", 13 if self.care.extra else 7) if self.visit == "break" else self.go("note", 7)

    def drank(self):
        if self.water_open:
            self.water_open = False
            self.care.drank()
            self.glass.hide()
            self.mood = 100
            self.say("drank", 3)
            self.go("pet", 3)

    def small_talk(self):
        if self.t == 8 * FPS and self.care.extra:
            self.say(self.care.extra, 5)
            self.care.extra = None

    def do_serve(self, over):
        self.small_talk()
        if over:
            self.clear_toys()                             # counts as not now
            self.go("walk", 4)

    def do_rest(self, over):
        self.small_talk()
        if over:
            self.go("sit", 4)

    def start_corner(self):
        self.dir = 1 if self.x - self.left > self.right - self.x else -1
        self.go("corner", 60)

    def do_corner(self, over):
        if self.run(1.4) == "wall" or over:
            self.go("sleep", 600)

    # -- brain
    def ask(self, what):
        """Menu request: works from any state."""
        self.clear_toys()
        self.queue = None
        if self.state in ("peek", "wait"):
            self.come_back()
        if self.air or self.state == "climb":
            if self.state == "climb":
                self.slip()
            self.queue = what
        else:
            self.start(what)

    def start(self, what):
        pad = 14 * self.S                                 # may have been off-screen
        self.x = max(self.left + pad, min(self.right - pad, self.x))
        if what in NEEDS_FLOOR and self.perch:
            self.queue, self.through = what, True         # hop down first
            self.launch(self.dir * 1.5 * self.S, -4 * self.S)
            return self.go("leap")
        getattr(self, "start_" + what)()

    def start_eat(self):
        self.say("eat")
        self.go("eat", 5)

    def start_nap(self):
        self.go("sleep", 40)

    def start_play(self):
        self.playing = 3
        self.go("chase", 12)

    def start_jump(self):
        spots = [s for s in self.ledges if s[3] != self.perch]
        if not spots:
            self.queue = None
            return self.go("sit", 3)
        t, x1, x2, h = random.choice(spots)
        pad = 16 * self.S
        self.goal = (min(max(self.x, x1 + pad), x2 - pad), t)
        self.dir = 1 if self.goal[0] >= self.x else -1
        self.go("aim", .8)

    def start_climb(self):
        self.dir = 1 if self.x - self.left > self.right - self.x else -1
        self.go("towall", 30)

    def start_hide(self):
        self.dir = 1 if self.x - self.left > self.right - self.x else -1
        self.peeks = random.randint(2, 4)
        self.go("leave", 30)

    def start_cup(self):
        s = self.ledge() if self.perch else None
        if not s and self.ledges and self.queue != "cup":
            self.start_jump()
            self.queue = "cup"
            return
        self.queue = None
        S = self.S
        if s:
            ends = [(x, d) for x, d in ((s[1], -1), (s[2], 1))
                    if self.left + 12 * S < x < self.right - 12 * S]
            if ends:
                self.edge, self.dir = min(ends, key=lambda e: abs(e[0] - self.x))
                self.go("tocup", 15)
                return
        if self.right - self.x < 60 * S or self.x - self.left < 60 * S:
            self.dir = 1 if self.x < (self.left + self.right) / 2 else -1
        self.edge = self.x + self.dir * 38 * S
        self.go("tocup", 0)

    def start_zoom(self):
        self.say("zoom")
        self.go("zoom", 6)

    def start_butterfly(self):
        self.toy = self.prop("bug0", self.x + self.dir * 60 * self.S, self.y - 60 * self.S)
        self.playing = 3
        self.go("chase", 14)

    def start_laser(self):
        self.toy = self.prop("laser", self.x + self.dir * 60 * self.S, self.y - 2 * self.S)
        self.toy_v, self.playing = 0, 4
        self.go("chase", 14)

    def start_tail(self):
        self.say("tail")
        self.go("tail", 3)

    def start_boxy(self):
        self.say("box", 2.5)
        self.go("box", 12)

    def start_gift(self):
        self.present = random.choice(("fish", "mouse"))
        self.go("carry", 9)

    def start_sneeze(self):
        self.go("sneeze", 1.2)

    def start_hairball(self):
        self.say("hork", 2)
        self.go("hork", 2.4)

    def start_doze(self):
        self.say("doze", 2.5)
        self.go("doze", 3)

    def start_steal(self):
        self.playing = 1
        self.go("chase", 10)

    def decide(self):
        hour = time.localtime().tm_hour
        night = hour >= 23 or hour < 6
        if self.focus.get():
            if min(self.x - self.left, self.right - self.x) > 40 * self.S:
                return self.start("corner")
            return self.go("sleep", 600)
        busy = self.idle() < 60                           # someone is working: tone it down
        if self.quiet.get():
            pick = random.choice(("loaf", "sleep", "sit"))
            return self.go(pick, random.uniform(20, 60))
        tired = self.energy < 25
        r = random.random()
        if self.mood < 35 and r < (.05 if busy else .4):
            self.say("bored", 2.5)
        elif r < (.01 if busy else .08):
            self.say("judge", 3)
        if not tired and random.random() < (.12 if busy else .38):
            w = {"jump": 5, "climb": 3, "hide": 4, "cup": 3, "zoom": 5 if night else 1.5,
                 "butterfly": 2, "laser": 2, "tail": 2, "boxy": 2.5, "gift": 2, "sneeze": 1.5,
                 "hairball": 1, "doze": 1.5}
            if not self.ledges:
                w["jump"] = 0
            if busy:
                w.update(zoom=.3, butterfly=.5, laser=.5)
            elif self.may_steal.get():
                w["steal"] = 4
            return self.start(random.choices(list(w), list(w.values()))[0])
        sleepy = 40 if tired else 14 if night else 4
        pick = random.choices(["walk", "sit", "groom", "loaf", "sleep", "stretch", "run", "chase"],
                              [30, 20, 12, 10, sleepy, 6, 0 if tired else 1 if busy else 6,
                               0 if tired or busy else 6])[0]
        secs = {"walk": (2, 7), "sit": (3, 7), "groom": (3, 5), "loaf": (6, 12),
                "sleep": (20, 45), "stretch": (1.8, 1.8), "run": (1, 2.5), "chase": (6, 9)}[pick]
        if pick in ("walk", "run"):
            self.dir = random.choice((-1, 1))
            self.muddy = pick == "walk" and random.random() < .3
        if pick == "chase":
            self.playing = 1
        self.go(pick, random.uniform(*secs))

    def target(self):
        if self.toy:
            return self.toy.x, self.toy.y
        return self.pointer()

    def update(self):
        self.t += 1
        st = self.state
        self.mood = max(0, self.mood - .012)
        gain = .06 if st == "sleep" else -.05 if st in ("run", "chase", "zoom") else -.006
        self.energy = min(100, max(0, self.energy + gain))
        self.stroke = max(0, self.stroke - self.S)
        self.move_toy()
        if self.air:
            return self.fly()
        if st not in ("held", "climb", "peek", "wait", "leave", "enter") and not self.grounded():
            return
        getattr(self, "do_" + st)(self.t >= self.dur)

    def grounded(self):
        """Check that what we stand on is still there; otherwise start falling."""
        if self.perch:
            r = window_rect(self.perch) if self.perch_rect else None
            moved = self.perch_rect and r != self.perch_rect
            if moved or not self.ledge():
                self.drop(startled=True)
                return False
            return True
        f = self.floor_y(self.x, self.y)
        if f > self.y + 2:
            self.drop()
            return False
        self.y = float(f)
        return True

    def drop(self, startled=False):
        self.clear_toys()
        self.queue = None
        if startled:
            self.say("moved")
        self.launch(0, 0)
        self.go("fall")

    def fly(self):
        S, old = self.S, self.y
        self.vy += self.G
        self.y += self.vy
        self.x += self.vx
        edge = 14 * S
        if self.x < self.left + edge or self.x > self.right - edge:
            self.x = max(self.left + edge, min(self.right - edge, self.x))
            self.vx *= -.5
        if self.state == "pounce" and math.dist(self.target(), self.centre()) < 30 * S:
            self.caught = True
        if self.vy <= 0:
            return
        best, on = self.floor_y(self.x, old), None
        if not self.through:
            for t, x1, x2, h in self.ledges:
                if old <= t <= self.y and x1 <= self.x <= x2 and t < best and window_rect(h):
                    best, on = t, h
        if self.y >= best:
            hard = self.vy > 9 * S
            self.y, self.vx, self.vy = float(best), 0.0, 0.0
            self.air = self.through = False
            self.perch, self.perch_rect = on, window_rect(on) if on else None
            self.landed(hard)

    def landed(self, hard):
        st = self.state
        if self.queue and st != "scared":
            q = self.queue
            if q != "cup":
                self.queue = None
            self.start(q)
        elif st == "fall":
            self.go("land", .5 if hard else .25)
        elif st == "pounce":
            self.end_pounce()
        elif st == "tumble":
            self.say("after")
            self.go("sit", 3)
        elif st == "leap":
            self.go("land", .2)

    def end_pounce(self):
        self.playing -= 1
        if self.caught and not self.toy and self.may_steal.get() and not self.press:
            self.playing = 0
            self.say("steal")
            self.dir = 1 if self.x < (self.left + self.right) / 2 else -1
            return self.go("steal", 2)
        if self.caught:
            self.say("caught")
            self.mood = min(100, self.mood + 8)
        if self.playing > 0:
            return self.go("chase", 10)
        if not self.caught:
            self.say("missed")
        self.clear_toys()
        self.go("sit", 3)

    def move_toy(self):
        p, S = self.toy, self.S
        if not p:
            return
        if p.kind == "laser":
            if self.n % 25 == 0:
                self.toy_v = random.choice((-5, -3, 0, 3, 5)) * S
            p.x += self.toy_v
        else:
            p.x += math.sin(self.n / 23) * 3 * S
            p.y = self.y if not self.air else self.floor_y(self.x, self.y)
            p.y -= (58 + 14 * math.sin(self.n / 11)) * S
            if self.n % 4 == 0:
                p.picture("bug" + str(self.n // 4 % 2))
        if not self.left + 20 * S < p.x < self.right - 20 * S:
            p.x = max(self.left + 20 * S, min(self.right - 20 * S, p.x))
            if p.kind == "laser":
                self.toy_v = -self.toy_v
        p.place()

    def run(self, speed, off_edge="fall"):
        """Move along whatever we stand on. off_edge: 'fall' or 'turn' at window ends."""
        S = self.S
        self.x += self.dir * speed * S
        s = self.ledge() if self.perch else None
        pad = 14 * S
        if self.x < self.left + pad or self.x > self.right - pad:
            self.x = max(self.left + pad, min(self.right - pad, self.x))
            self.dir = -self.dir
            return "wall"
        if self.perch and not s:
            if off_edge == "turn":
                self.x -= self.dir * speed * S * 2
                self.dir = -self.dir
            else:
                self.launch(self.dir * speed * S, -1.5 * S)
                self.go("fall")
            return "edge"
        return None

    # one method per state; `over` = its time is up
    def do_held(self, over):
        px, py = self.pointer()
        ny = py + 44 * self.S                             # dangle from the scruff
        self.vx = self.vx * .6 + (px - self.x) * .4
        self.vy = self.vy * .6 + (ny - self.y) * .4
        self.x, self.y = float(px), float(ny)

    def do_idle(self, over):
        if over:
            self.decide()

    do_sit = do_note = do_groom = do_loaf = do_stretch = do_idle

    def do_fall(self, over):
        self.launch(0, 0)

    do_leap = do_pounce = do_tumble = do_fall

    def do_scared(self, over):
        if over:
            self.go("flee", random.uniform(1.6, 2.6))

    def do_land(self, over):
        if over:
            self.go("flee", 1.2) if random.random() < .3 else self.go("groom", 3)

    def do_walk(self, over):
        self.run(.7, "turn" if self.t % 2 else "fall")
        if self.muddy and self.t % 14 == 0 and not self.air:
            self.prop("paw", self.x - self.dir * 12 * self.S, self.y - self.S, 4, fade=True)
        if over and not self.air:
            self.decide()

    def do_run(self, over):
        self.run(3.4)
        if over and not self.air:
            self.go("sit", 3)

    def do_flee(self, over):
        self.run(4.6)
        if over and not self.air:
            self.go("sit", 3)

    def do_zoom(self, over):
        self.run(6.5)
        if over:
            self.go("loaf", 6)

    def do_pet(self, over):
        if self.t % 10 == 1:
            self.spawn("heart")
        if over:
            self.go("sit", 3)

    def do_sleep(self, over):
        if self.t % 45 == 20:
            self.spawn("z")
        if over:
            self.go("stretch", 1.8)

    def do_eat(self, over):
        if over:
            self.mood = 100
            self.spawn("heart")
            self.go("groom", 4)

    def do_box(self, over):
        if over:
            self.go("stretch", 1.8)

    def do_chase(self, over):
        tx, _ = self.target()
        if abs(tx - self.x) < 55 * self.S:
            self.go("crouch", .9)
        elif over:
            self.clear_toys()
            self.go("sit", 3)
        else:
            self.dir = 1 if tx > self.x else -1
            self.run(3.2)
            if self.air:
                self.clear_toys()

    def do_crouch(self, over):
        if over:
            tx, ty = self.target()
            S = self.S
            rise = min(max(self.y - ty - 20 * S, 26 * S), 130 * S)
            self.caught = False
            self.go("pounce")
            reach = max(-120 * S, min(120 * S, tx - self.x))
            self.leap_to(self.x + reach, self.y, rise / S)

    def do_aim(self, over):
        if over:
            self.go("leap")
            self.leap_to(*self.goal)

    def do_towall(self, over):
        if self.run(2) == "wall":
            self.dir = -self.dir                          # face the wall again
            self.x = float(self.right if self.dir > 0 else self.left)
            self.y -= 34 * self.S
            self.go("climb")
            self.rot = 1 if self.dir > 0 else 3
        elif over and not self.air:
            self.go("sit", 2)

    def do_climb(self, over):
        self.y -= .9 * self.S
        top = self.monitor(self.x, self.y)[1][1]
        if self.y < top + 42 * self.S or (self.t > 40 and random.random() < .006):
            self.slip()

    def slip(self):
        self.say("slip")
        self.x -= self.dir * 28 * self.S
        self.y += 20 * self.S
        self.dir = -self.dir
        self.go("fall")
        self.launch(self.dir * random.uniform(1, 5) * self.S, -2 * self.S)

    def do_leave(self, over):
        self.x += self.dir * 3.4 * self.S
        out = 45 * self.S
        if self.x < self.left - out or self.x > self.right + out:
            self.go("wait", random.uniform(1, 2.5))

    def do_wait(self, over):
        self.x, self.y = AWAY, 0.0
        if not over:
            return
        if self.peeks <= 0:
            return self.come_back()
        self.peeks -= 1
        S = self.S
        l, t, r, b = random.choice(self.mons)[1]
        spot = random.choice(("left", "right", "bottom", "top") + ("window",) * 2)
        self.behind = None
        if spot == "window" and self.ledges:
            y, x1, x2, h = random.choice(self.ledges)
            self.x, self.y, self.rot = random.uniform(x1 + 20 * S, x2 - 20 * S), y, 0
            self.behind = (h, window_rect(h))
        elif spot in ("left", "right"):
            self.x, self.rot = (l, 3) if spot == "left" else (r, 1)
            self.y = random.uniform(t + 50 * S, b - 50 * S)
        else:
            self.x = random.uniform(l + 50 * S, r - 50 * S)
            self.y, self.rot = (t, 2) if spot == "top" else (b, 0)
        self.dir, self.rise, self.ducking = 1, 0, False
        self.go("peek", random.uniform(3, 6))

    def do_peek(self, over):
        if self.behind and window_rect(self.behind[0]) != self.behind[1]:
            self.ducking = True
        if self.ducking:
            self.rise -= 4
            if self.rise <= 0:
                self.go("wait", random.uniform(.6, 2))
            return
        if self.rise < 24:
            self.rise += 1
            if self.rise == 24 and random.random() < .6:
                self.say("peek")
        if over:
            self.ducking = True
        elif self.rise > 12 and math.dist(self.pointer(), self.centre()) < 42 * self.S:
            self.duck()

    def duck(self):
        self.ducking = True
        self.say("duck", 1)

    def come_back(self):
        self.dir = random.choice((-1, 1))
        self.x = float(self.left - 40 * self.S if self.dir > 0 else self.right + 40 * self.S)
        self.y = float(self.floor_y(self.x, self.monitor(self.x, 0)[1][3]))
        self.perch = None
        self.bubble_until = 0
        self.go("enter")

    def do_enter(self, over):
        self.x += self.dir * 1.4 * self.S
        if self.left + 30 * self.S < self.x < self.right - 30 * self.S:
            self.go("sit", 2)

    def do_tocup(self, over):
        S = self.S
        spot = self.edge - self.dir * 38 * S
        if abs(self.x - spot) > 3 * S and not over:
            keep, self.dir = self.dir, 1 if spot > self.x else -1
            self.x += self.dir * min(2 * S, abs(self.x - spot))
            if self.dir != keep and abs(self.x - spot) <= 3 * S:
                self.dir = keep
            self.cup_dir = 1 if self.edge > spot else -1
            return
        self.dir = 1 if self.edge > self.x else -1
        self.cup = self.prop("cup", self.edge - self.dir * 7 * S, self.y, flip=self.dir < 0)
        self.go("push")

    def do_push(self, over):
        S = self.S
        if not self.cup:
            return self.go("sit", 2)
        if self.t > 25 and self.t % 26 == 16:
            self.cup.x += self.dir * 4 * S
            self.cup.place()
            if (self.cup.x - self.edge) * self.dir > 3 * S:
                self.cup.falling, self.cup.vy = True, -S
                self.cup = None
                self.say("cup", 2.5)
                self.go("sit", 4)

    def do_tail(self, over):
        if self.t % 5 == 0:
            self.dir = -self.dir
        if over:
            self.say("dizzy")
            self.go("sit", 3)

    def do_carry(self, over):
        tx = self.pointer()[0]
        if abs(tx - self.x) > 30 * self.S and not over:
            self.dir = 1 if tx > self.x else -1
            self.run(1.4)
            return
        self.gift = self.prop(self.present, self.x + self.dir * 26 * self.S, self.y)
        self.say("gift", 3)
        self.go("offer", 10)

    def do_offer(self, over):
        if over:
            self.say("ungrateful", 2.5)
            self.clear_toys()
            self.go("loaf", 6)

    def do_sneeze(self, over):
        if over:
            self.say("sneeze", 1)
            self.launch(-self.dir * 5 * self.S, -4 * self.S)
            self.go("tumble")

    def do_hork(self, over):
        if over:
            self.prop("hairball", self.x + self.dir * 30 * self.S, self.y, 7, fade=True)
            self.say("hairball", 2.5)
            self.go("sit", 3)

    def do_doze(self, over):
        self.run(.4, "turn")
        if over:
            self.go("sleep", 15)

    def do_steal(self, over):
        self.run(3)
        if over or self.air:
            self.say("drop")
            if not self.air:
                self.go("sit", 3)
            return
        self.move_pointer(self.x + self.dir * 24 * self.S, self.y - 20 * self.S)

    # -- picture
    def frame(self):
        st, t = self.state, self.t
        self.blink = self.blink - 1 if self.blink > 0 else random.randint(60, 150)
        eyes = "shut" if self.blink < 4 else "open"
        px, py = self.pointer()
        d = {0: px - self.x, 1: self.y - py, 2: self.x - px, 3: py - self.y}[self.rot]
        look = 0 if abs(d) < 40 * self.S else 1 if d > 0 else -1
        look *= self.dir                                  # sprite may be mirrored
        gaze = (("eyes", eyes), ("look", look))
        if st in ("sit", "offer", "serve", "note"):
            return "sit", t // 6 % 8, gaze + (("mouth", "flat" if self.mood < 35 else "w"),)
        if st == "pet":
            return "sit", t // 5 % 8, (("eyes", "happy"),)
        if st == "groom":
            return "sit", t // 7 % 8, (("groom", True),)
        if st == "sneeze":
            return "sit", 0, (("eyes", "shut"), ("mouth", "open" if t // 8 % 2 else "flat"))
        if st == "loaf":
            return "loaf", t // 16 % 4, gaze
        if st == "box":
            return "box", t // 20 % 2, gaze
        if st == "peek":
            return "peek", max(0, self.rise), gaze
        if st in ("run", "chase", "tail", "leave", "steal"):
            return "run", t // 2 % 6, (("ears", "up"),)
        if st in ("flee", "zoom"):
            return "run", t // 2 % 6, (("eyes", "wide"),)
        if st in ("pounce", "leap"):
            return "run", 0, (("ears", "up"), ("eyes", "wide"))
        if st in ("held", "fall", "tumble"):
            return "held", t // (4 if st == "held" else 2) % 8, ()
        if st in ("land", "aim"):
            return "crouch", 1 if st == "land" else t // 3 % 4, ()
        if st == "hork":
            return "crouch", t // 4 % 4, (("eyes", "shut"), ("mouth", "open"))
        if st in ("stretch", "rest"):
            return "stretch", min(t % 70 // 5, 3), ()
        if st == "visit":
            return "walk", t // 2 % 8, (("item", "glass"),) if self.water_open else ()
        if st == "push":
            k = t % 26 if t > 25 else 0
            return "push", 2 if 14 <= k < 20 else 1 if 8 <= k < 24 else 0, ()
        if st == "carry":
            return "walk", t // 2 % 8, (("item", self.present),)
        if st == "doze":
            return "walk", t // 5 % 8, (("eyes", "shut"),)
        if st in ("walk", "towall", "climb", "enter", "tocup", "corner"):
            return "walk", t // (3 if st == "walk" else 2) % 8, ()
        rate, n = {"scared": (2, 2), "crouch": (3, 4), "sleep": (18, 4), "eat": (6, 4)}[st]
        return st, t // rate % n, ()

    def draw(self):
        S, z = self.S, self.size
        if self.state != "wait":
            name, f, opts = self.frame()
            key = (name, f, self.dir < 0, self.rot, opts)
            if key not in self.images:
                self.images[key] = self.make_image(sprite(*key))
            img = self.images[key]
            ix, iy = (z - img.width()) // 2, z - img.height()
            self.c.itemconfig(self.item, image=img)
            self.c.coords(self.item, ix, iy)
            fx, fy = ((36, FLOOR+2), (FLOOR+2, 36), (36, H-FLOOR-2), (H-FLOOR-2, 36))[self.rot]
            self.root.geometry(f"{z}x{z}+{round(self.x) - ix - fx*S}+{round(self.y) - iy - fy*S}")
        else:
            self.root.geometry(f"{z}x{z}+{AWAY}+0")
        for p in self.parts[:]:
            p[1] -= 1
            self.c.move(p[0], math.sin(p[1] / 5) * S / 3, -S * .5)
            if p[1] <= 0:
                self.c.delete(p[0])
                self.parts.remove(p)
        if self.n < self.bubble_until and self.state != "wait":
            cx, cy = self.centre()
            w, h = self.words.winfo_reqwidth(), self.words.winfo_reqheight()
            l, t, r, b = self.monitor(cx, cy)[1]
            by = cy - 34 * S - h
            if by < t:
                by = cy + 30 * S
            self.bub.geometry(f"+{round(max(l, min(r - w, cx - w / 2)))}+{round(by)}")
        else:
            self.bub.geometry(f"+{AWAY}+0")

    def tick(self):
        self.root.after(1000 // FPS, self.tick)
        self.n += 1
        if self.n % 15 == 0:
            was, self.hidden = self.hidden, fullscreen_app()
            if self.hidden and not was:                   # game or video: vanish
                self.clear_toys()
                for w in [self.root, self.bub] + [p.win for p in self.props]:
                    w.geometry(f"+{AWAY}+0")
        if self.n % FPS == 0:
            self.care_beat()
        if self.hidden:
            return
        if self.n % 6 == 0:
            self.look_around()
        if self.n % 60 == 0:                              # stay above other windows
            u32.SetWindowPos(self.hwnd, -1, 0, 0, 0, 0, 0x13)
        self.step()

    def step(self):
        self.update()
        for p in self.props:
            if not p.free:
                p.step()
        self.draw()


if __name__ == "__main__":
    _lock = ctypes.windll.kernel32.CreateMutexW(None, False, "desktop-cat-pet")
    if ctypes.windll.kernel32.GetLastError() != 183:      # only one cat at a time
        pet = Pet()
        pet.tick()
        pet.root.mainloop()
