#!/usr/bin/env python3
"""One Image: Grandpa Napping Through His Own Birthday Surprise.

Pure-stdlib rasterizer + PNG encoder. 2048x2048 supersampled, box-downscaled
to 1024x1024, encoded with zlib/struct. Deterministic, no network, no deps.
"""
import os, struct, zlib, math

OUT = 1024
SS = 2
S = OUT * SS


def hx(s):
    s = s.lstrip('#')
    return bytes((int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255))


def mix(a, b, t):
    return bytes((int(a[i] + (b[i] - a[i]) * t) for i in range(3))) + b'\xff'


P = {
    'ink': hx('#33231b'),
    'wall_a': hx('#f7e7c6'), 'wall_b': hx('#e7c391'),
    'arch': hx('#fcf1d8'), 'arch2': hx('#f6e4bd'),
    'rail': hx('#a9713f'), 'rail2': hx('#c78a52'),
    'fl_a': hx('#c99a6a'), 'fl_b': hx('#a97a4d'), 'plank': hx('#8a5c34'),
    'rug': hx('#1f5f5a'), 'rug2': hx('#17504c'), 'ring': hx('#b4533a'),
    'rim': hx('#d9b45a'),
    'chair': hx('#c34a2f'), 'chair2': hx('#a83a22'), 'chair3': hx('#d15f3f'),
    'chair4': hx('#8e2f1b'), 'wood': hx('#6f4526'),
    'skin': hx('#f4cda4'), 'skin2': hx('#e9b78c'), 'skin3': hx('#d99f72'),
    'hair': hx('#f7f3ea'), 'hair2': hx('#ded6c7'),
    'glass': hx('#2f3a46'), 'lens': hx('#cfe4ef'),
    'card': hx('#dda93f'), 'card2': hx('#c4912c'), 'card3': hx('#b07f22'),
    'shirt': hx('#eae1cb'), 'blank': hx('#2c7f78'), 'blank2': hx('#46a49a'),
    'stripe': hx('#d9683c'), 'stripe2': hx('#f0c34e'),
    'rose': hx('#d94a7a'), 'rose2': hx('#b93a63'), 'rose3': hx('#ef7ba3'),
    'teal': hx('#2fa39a'), 'teal2': hx('#1d7f78'),
    'gold': hx('#eab63c'), 'gold2': hx('#c9962a'),
    'red': hx('#d8403a'), 'red2': hx('#b52f2a'),
    'blue': hx('#4f8fd9'), 'blue2': hx('#366fb4'),
    'purple': hx('#8a5aa0'), 'pink': hx('#e05a8a'), 'green': hx('#4a9b6e'),
    'violet': hx('#6a5ab0'), 'lime': hx('#9dc24a'),
    'white': hx('#fdfaf3'), 'gift': hx('#3f7fbf'), 'ribbon': hx('#d94a7a'),
    'cake': hx('#f6e6cb'), 'frost': hx('#fff5e4'), 'frost2': hx('#f3dfc4'),
    'flame': hx('#f0a02c'), 'flame2': hx('#fbd977'),
    'khaki': hx('#c9a06a'),
}


class Canvas:
    def __init__(self, bg):
        self.px = bytearray(bg * (S * S))

    def span(self, y, x0, x1, c):
        if y < 0 or y >= S:
            return
        if x0 < 0:
            x0 = 0
        if x1 > S:
            x1 = S
        if x1 <= x0:
            return
        i = (y * S + x0) * 4
        self.px[i:i + (x1 - x0) * 4] = c * (x1 - x0)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(int(y0), int(y1) + 1):
            self.span(y, int(x0), int(x1), c)

    def poly(self, pts, c):
        n = len(pts)
        if n < 3:
            return
        ys = [p[1] for p in pts]
        y0 = int(math.floor(min(ys)))
        y1 = int(math.ceil(max(ys)))
        edges = []
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            if ay == by:
                continue
            if ay > by:
                ax, ay, bx, by = bx, by, ax, ay
            edges.append((ay, by, ax, (bx - ax) / (by - ay)))
        for y in range(max(0, y0), min(S - 1, y1) + 1):
            yc = y + 0.5
            xs = [e[2] + e[3] * (yc - e[0]) for e in edges if e[0] <= yc < e[1]]
            if len(xs) < 2:
                continue
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.span(y, int(round(xs[k])), int(round(xs[k + 1])), c)

    def ell(self, cx, cy, rx, ry, c, rot=0.0):
        if rot:
            pts = []
            ca, sa = math.cos(rot), math.sin(rot)
            for k in range(44):
                th = 2 * math.pi * k / 44
                x = rx * math.cos(th)
                y = ry * math.sin(th)
                pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
            self.poly(pts, c)
            return
        y0 = int(cy - ry)
        y1 = int(cy + ry) + 1
        for y in range(max(0, y0), min(S - 1, y1) + 1):
            d = (y + 0.5 - cy) / ry
            if abs(d) >= 1.0:
                continue
            hw = rx * math.sqrt(1.0 - d * d)
            self.span(y, int(cx - hw), int(cx + hw), c)

    def stroke(self, pts, c, w):
        r = w / 2.0
        for i in range(len(pts) - 1):
            ax, ay = pts[i]
            bx, by = pts[i + 1]
            dx, dy = bx - ax, by - ay
            L = math.hypot(dx, dy) or 1e-6
            nx, ny = -dy / L * r, dx / L * r
            self.poly([(ax + nx, ay + ny), (bx + nx, by + ny),
                       (bx - nx, by - ny), (ax - nx, ay - ny)], c)
        for x, y in pts:
            self.ell(x, y, r, r, c)


cv = Canvas(P['wall_a'])


# ------------------------------------------------------------ scene-space wrappers
def sc(v):
    return v * SS


def rect(x0, y0, x1, y1, c):
    cv.rect(sc(x0), sc(y0), sc(x1), sc(y1), P[c])


def poly(pts, c):
    cv.poly([(sc(x), sc(y)) for x, y in pts], P[c])


def ell(cx, cy, rx, ry, c, rot=0.0):
    cv.ell(sc(cx), sc(cy), sc(rx), sc(ry), P[c], rot)


def st(pts, c, w):
    cv.stroke([(sc(x), sc(y)) for x, y in pts], P[c], sc(w))


def qbez(p0, p1, p2, n=22):
    o = []
    for k in range(n + 1):
        t = k / n
        a = (1 - t) ** 2
        b = 2 * (1 - t) * t
        c = t * t
        o.append((a * p0[0] + b * p1[0] + c * p2[0],
                  a * p0[1] + b * p1[1] + c * p2[1]))
    return o


def cbez(p0, p1, p2, p3, n=26):
    o = []
    for k in range(n + 1):
        t = k / n
        u = 1 - t
        a, b, c, d = u ** 3, 3 * u * u * t, 3 * u * t * t, t ** 3
        o.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                  a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return o


def form(pts, c, ow=7.0):
    st(pts + [pts[0]], 'ink', ow * 2)
    poly(pts, c)


def oe(cx, cy, rx, ry, c, ow=7.0, rot=0.0):
    ell(cx, cy, rx + ow, ry + ow, 'ink', rot)
    ell(cx, cy, rx, ry, c, rot)


def rotp(pts, cx, cy, rot):
    ca, sa = math.cos(rot), math.sin(rot)
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]


def rpoly(pts, cx, cy, rot, c):
    poly(rotp(pts, cx, cy, rot), c)


def rstroke(pts, cx, cy, rot, c, w):
    st(rotp(pts, cx, cy, rot), c, w)


def lcg(seed):
    st_ = [seed & 0xFFFFFFFF]

    def nxt():
        st_[0] = (1103515245 * st_[0] + 12345) & 0x7FFFFFFF
        return st_[0] / 0x7FFFFFFF
    return nxt


# ------------------------------------------------------------ PNG output
def downscale(cv):
    out = bytearray(OUT * OUT * 4)
    src = cv.px
    o = 0
    for y in range(OUT):
        r0 = (y * 2) * S * 4
        r1 = r0 + S * 4
        for x in range(OUT):
            i = r0 + x * 2 * 4
            j = r1 + x * 2 * 4
            out[o] = (src[i] + src[i + 4] + src[j] + src[j + 4]) >> 2
            out[o + 1] = (src[i + 1] + src[i + 5] + src[j + 1] + src[j + 5]) >> 2
            out[o + 2] = (src[i + 2] + src[i + 6] + src[j + 2] + src[j + 6]) >> 2
            out[o + 3] = 255
            o += 4
    return out


def png_bytes(rgb, w, h):
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += rgb[y * w * 4:(y + 1) * w * 4]
    def chunk(tag, data):
        return (struct.pack('>I', len(data)) + tag + data +
                struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF))
    ihdr = struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) +
            chunk(b'IDAT', zlib.compress(bytes(raw), 9)) +
            chunk(b'IEND', b''))


# ------------------------------------------------------------ background
def background():
    for y in range(0, OUT, 8):
        rect(0, y, OUT, y + 8, 'wall_a' if False else 'wall_a')
        # gradient bands drawn as full-width rects
    for y in range(0, 800, 8):
        t = y / 800.0
        c = mix(P['wall_a'], P['wall_b'], t * 0.9)
        for yy in range(sc(y), sc(y + 8)):
            cv.span(yy, 0, S, c)
    # arch window glow behind chair
    for f, col, al in ((1.0, 'arch2', 0.55), (0.9, 'arch', 0.8), (0.78, 'white', 0.6)):
        cx, cy = 512, 470
        pts = [(cx - 232 * f, 880), (cx - 232 * f, 430)]
        pts += qbez((cx - 232 * f, 430), (cx - 232 * f, 196), (cx, 196 * f + 430 * (1 - f)), 20)[1:]
        pts += qbez((cx, 196 * f + 430 * (1 - f)), (cx + 232 * f, 196), (cx + 232 * f, 430), 20)[1:]
        pts += [(cx + 232 * f, 880)]
        poly(pts, col, ) if False else poly(pts, col)
    st([(266, 880), (266, 430)] + qbez((266, 430), (266, 232), (758, 232), 22)[1:] +
       [(758, 880)], 'floor1', 5.0) if False else None
    st([(262, 880), (262, 432)] + qbez((262, 432), (262, 228), (762, 228), 24)[1:] +
       [(762, 880)], 'rail2', 5.0)
    # baseboard + floor (bottom ~25%)
    rect(0, 812, 1024, 1024, 'fl_a')
    for y in range(812, 1024, 8):
        t = (y - 812) / 212.0
        c = mix(P['fl_a'], P['fl_b'], t * 0.85)
        for yy in range(sc(y), sc(y + 8)):
            cv.span(yy, 0, S, c)
    rect(0, 796, 1024, 822, 'rail')
    rect(0, 796, 1024, 806, 'rail2')
    # plank seams converging slightly
    for x in (-40, 120, 280, 440, 600, 760, 920, 1080):
        xb = 512 + (x - 512) * 1.18
        st([(x, 822), (xb, 1024)], 'plank', 4.0)
    for y in (884, 962):
        st([(0, y), (1024, y)], 'plank', 4.0)


def rug():
    ell(512, 892, 372, 96, 'ink')
    ell(512, 892, 362, 88, 'rug2')
    ell(512, 892, 300, 72, 'ring')
    ell(512, 892, 268, 62, 'rug')
    ell(512, 892, 216, 46, 'rim')
    ell(512, 892, 204, 42, 'rug2')
    ell(512, 892, 150, 28, 'rug')
    for k in range(18):
        a = 2 * math.pi * k / 18
        ell(512 + 330 * math.cos(a), 892 + 80 * math.sin(a), 12, 6, 'rim')


def bunting():
    cols = ['red', 'gold', 'teal', 'rose', 'blue', 'lime', 'purple']
    P1 = qbez((0, 14), (260, 214), (512, 214), 40)
    P2 = qbez((512, 214), (764, 214), (1024, 14), 40)
    path = P1 + P2
    # ropes
    st(path, 'ink', 7.0)
    st(path, 'khaki', 3.0)
    # flags along path
    for i in range(1, 20):
        idx = i * len(path) // 20
        px, py = path[min(idx, len(path) - 1)]
        c = cols[i % len(cols)]
        poly([(px - 30, py - 2), (px + 30, py - 2), (px + 2, py + 68)], 'ink')
        poly([(px - 23, py + 3), (px + 23, py + 3), (px + 1, py + 58)], c)
        poly([(px - 12, py + 3), (px - 2, py + 3), (px + 1, py + 58)], 'white')



def balloon(cx, cy, rx, ry, c, c2, anchor=None, curl=1.0):
    if anchor:
        st([(cx, cy + ry + 6), anchor], 'string', 3.0)
    else:
        p = cbez((cx, cy + ry + 6), (cx + 20 * curl, cy + ry + 80),
                 (cx - 34 * curl, cy + ry + 150), (cx + 6 * curl, cy + ry + 218), 24)
        st(p, 'ink', 8.0)
        st(p, 'khaki', 4.0)
    # knot
    poly([(cx - 11, cy + ry - 2), (cx + 11, cy + ry - 2), (cx, cy + ry + 16)], 'ink')
    ell(cx, cy, rx + 8, ry + 8, 'ink')
    ell(cx, cy, rx, ry, c)
    ell(cx + rx * 0.42, cy + ry * 0.30, rx * 0.72, ry * 0.66, c2)
    ell(cx - rx * 0.36, cy - ry * 0.44, rx * 0.18, ry * 0.24, 'white')
    ell(cx + rx * 0.30, cy + ry * 0.55, rx * 0.12, ry * 0.14, 'white')


def balloons():
    # top-left cluster
    balloon(96, 300, 52, 64, 'red', 'red2', None, 1.0)
    balloon(64, 196, 44, 54, 'teal', 'teal2', None, -1.0)
    balloon(180, 232, 40, 50, 'gold', 'gold2', None, 0.4)
    # top-right cluster
    balloon(930, 322, 52, 64, 'rose', 'rose2', None, -1.0)
    balloon(980, 214, 44, 56, 'teal', 'teal2', None, 1.0)
    balloon(872, 250, 40, 50, 'gold', 'gold2', None, -0.6)


# ------------------------------------------------------------ armchair
def armchair():
    # wingback front-on
    form([(280, 902), (280, 330), (744, 330), (744, 902)], 'chair', 8.0)
    form([(294, 900), (294, 334), (730, 334), (730, 900)], 'chair2', 8.0)
    # rolled arms
    ell(280, 330, 40, 44, 'chair')
    ell(744, 330, 40, 44, 'chair')
    ell(286, 330, 26, 28, 'chair2')
    ell(738, 330, 26, 28, 'chair2')
    # cushion behind grandpa
    ell(512, 320, 186, 62, 'chair2')
    ell(512, 318, 174, 50, 'chair')
    # seat cushion
    rect(310, 812, 714, 854, 'chair')
    rect(322, 814, 702, 852, 'chair2')
    rect(330, 854, 714, 898, 'chair')
    rect(342, 856, 702, 896, 'chair2')
    # legs
    st([(302, 904), (290, 948)], 'wood', 14)
    st([(722, 904), (734, 948)], 'wood', 14)
    st([(362, 904), (354, 944)], 'wood', 12)
    st([(662, 904), (670, 944)], 'wood', 12)
    for x0, y0, x1, y1 in ((300, 894, 310, 926), (714, 894, 704, 926),
                           (362, 894, 372, 922), (662, 894, 652, 922)):
        st([(x0, y0), (x1, y1)], 'wood', 8)


def grandpa():
    soft(512, 604, 270, 210, 'ink', 0.14)
    ell(512, 604, 262, 204, 'skin')
    ell(512, 602, 250, 194, 'skin2')
    # head shape
    ell(512, 420, 186, 152, 'skin')
    ell(512, 418, 180, 148, 'skin2')
    # side hair tufts
    ell(330, 418, 58, 44, 'hair')
    ell(694, 418, 58, 44, 'hair')
    ell(330, 418, 34, 30, 'hair2')
    ell(694, 418, 34, 30, 'hair2')
    # bald head dome shading
    ell(512, 392, 116, 94, 'skin3')
    # Two closed eyes and round glasses slipped below them, slightly askew.
    for x, y in ((446, 422), (568, 412)):
        st(qbez((x-24, y), (x, y+19), (x+24, y-2)), 'ink', 6)
        st(qbez((x-23, y-22), (x, y-33), (x+23, y-24)), 'hair', 8)
        oe(x, y+35, 36, 27, 'glass', 4)
        ell(x, y+35, 31, 22, 'skin2')
        st([(x-18, y+34), (x-7, y+24)], 'white', 3)
    st(qbez((483, 456), (506, 432), (531, 446)), 'glass', 5)
    st([(406, 456), (358, 432)], 'glass', 5)
    st([(608, 446), (660, 423)], 'glass', 5)
    oe(508, 477, 24, 18, 'skin2', 4)
    # mustache big
    poly([(348, 482), (676, 482), (670, 494), (512, 520), (354, 494)], 'ink')
    poly([(356, 484), (668, 484), (664, 496), (512, 516), (360, 496)], 'white')
    ell(512, 496, 62, 20, 'ink')
    ell(512, 496, 38, 14, 'white')
    # mouth slightly open
    ell(512, 522, 14, 24, 'ink')
    ell(512, 522, 8, 16, 'skin')
    # snore bubble
    ell(528, 512, 24, 24, 'ink', ) if False else ell(528, 512, 24, 24, 'ink')
    ell(528, 512, 16, 16, 'skin')
    ell(536, 508, 4, 4, 'white')
    # crooked party hat tilted opposite head tilt
    phat(512, 300, 84, 76, 'rose', 'gold', -0.20, 14)
    # body cardigan over shirt
    rect(310, 564, 714, 622, 'shirt')
    form([(310, 600), (714, 600), (714, 770), (310, 770)], 'card', 8.0)
    rect(322, 568, 702, 622, 'shirt')
    # button
    ell(512, 688, 10, 10, 'ink')
    ell(512, 688, 4, 4, 'gold')
    # arms folded on belly
    st([(378, 656), (428, 656)], 'skin', 20)
    st([(646, 656), (596, 656)], 'skin', 20)
    st([(428, 656), (496, 656)], 'skin', 20)
    st([(596, 656), (528, 656)], 'skin', 20)
    oe(490, 651, 37, 19, 'skin', 4, 0.12)
    oe(539, 669, 36, 19, 'skin', 4, -0.12)
    for x in (479, 490, 529, 540):
        st([(x, 659), (x+2, 669)], 'skin3', 2)
    # knitted blanket over lap/legs
    rect(310, 710, 714, 770, 'blank')
    rect(322, 712, 702, 766, 'blank2')
    for k in range(0, 404, 48):
        x = 310 + k
        st([(x, 712), (x + 20, 768)], 'stripe', 8)
    rect(322, 720, 702, 894, 'blank')
    rect(334, 722, 690, 890, 'blank2')
    for k in range(0, 356, 48):
        x = 322 + k
        st([(x, 722), (x + 18, 890)], 'stripe', 7)
    ell(330, 890, 14, 16, 'ink')
    ell(694, 890, 14, 16, 'ink')
    ell(330, 890, 8, 10, 'blank2')
    ell(694, 890, 8, 10, 'blank2')
    # feet on stool / dangling slipper
    ell(562, 870, 32, 30, 'skin')
    ell(562, 870, 18, 18, 'blank2')
    ell(562, 870, 10, 8, 'white')
    # dangling slipper on right foot
    ell(604, 852, 30, 26, 'ink')
    ell(604, 852, 22, 18, 'red')
    ell(606, 844, 6, 6, 'gold')
    # footstool left foot
    rect(580, 872, 658, 906, 'wood')
    rect(586, 874, 652, 904, 'chair2')

def soft(cx, cy, rx, ry, c, alpha=0.16):
    color = P[c]
    for scale in (1.0, 0.85, 0.65):
        tables = [bytes(int(v * (1-alpha) + color[ch] * alpha) for v in range(256))
                  for ch in range(3)]
        for y in range(max(0, int((cy-ry*scale)*SS)), min(S, int((cy+ry*scale)*SS))):
            d = (y/SS-cy)/(ry*scale)
            hw = rx*scale*math.sqrt(max(0, 1-d*d))
            lo, hi = max(0, int((cx-hw)*SS)), min(S, int((cx+hw)*SS))
            start, end = (y*S+lo)*4, (y*S+hi)*4
            for ch in range(3):
                cv.px[start+ch:end:4] = cv.px[start+ch:end:4].translate(tables[ch])


out_ell = oe
P['string'] = P['khaki']
P['candle'] = P['blue']


def phat(cx, cy, w, h, c1, c2, rot, pom):
    rpoly([(-w / 2 - 4, 6), (w / 2 + 4, 6), (0, -h - 4)], cx, cy, rot, 'ink')
    rpoly([(-w / 2, 0), (w / 2, 0), (0, -h)], cx, cy, rot, c1)
    for t, col in ((0.3, c2), (0.62, c2)):
        hw = w / 2 * (1 - t)
        y = t * h
        rpoly([(-hw, -y - 2), (hw, -y - 2), (hw * 0.9, -y + h * 0.22),
               (-hw * 0.9, -y + h * 0.22)], cx, cy, rot, col)
    rpoly([(-w / 2, 0), (w / 2, 0), (w / 2 - 2, 7), (-w / 2 + 2, 7)], cx, cy, rot, 'ink')
    sa, ca = math.sin(rot), math.cos(rot)
    ax = cx + (h + pom * 0.4) * sa
    ay = cy - (h + pom * 0.4) * ca
    oe(ax, ay, pom, pom, 'white', 5.0)

# ------------------------------------------------------------ family figures
def woman_cake():
    # tiptoeing in, holding cake at chest height, mouth mid-shout
    soft(180, 776, 140, 20, 'fl_b')
    out_ell(132, 752, 22, 13, 'red', 5)
    out_ell(238, 754, 22, 13, 'red', 5)
    st([(140, 660), (146, 706)], 'ink', 14)  # legs
    st([(216, 662), (226, 706)], 'ink', 14)
    poly([(120, 586), (244, 578), (272, 752), (104, 750)], 'ink')
    poly([(128, 588), (236, 580), (264, 744), (112, 742)], 'rose')
    poly([(176, 590), (236, 582), (258, 742), (176, 738)], 'rose2')
    # head leaning back
    oe(156, 522, 48, 54, 'skin', 6)
    ell(156, 540, 40, 30, 'rose2')
    # open shout mouth -> grimace
    poly([(126, 528), (168, 534), (150, 552)], 'ink')
    ell(126, 526, 8, 6, 'white')
    # raised brow + wide eyes
    st(qbez((112, 496), (126, 490), (140, 498), 10), 'ink', 4)
    st(qbez((164, 496), (178, 488), (190, 494), 10), 'ink', 4)
    oe(126, 522, 9, 10, 'white', 3)
    oe(172, 520, 9, 10, 'white', 3)
    ell(126, 524, 4, 5, 'ink')
    ell(172, 522, 4, 5, 'ink')
    # party hat
    phat(158, 476, 60, 58, 'teal', 'gold', -0.28, 10)
    # arms holding plate up
    st([(150, 600), (210, 620)], 'skin', 16)
    st([(240, 596), (252, 616)], 'skin', 16)
    oe(214, 622, 16, 14, 'skin', 3)
    oe(248, 610, 14, 13, 'skin', 3)
    # plate + cake with 5 lit candles
    ell(280, 616, 92, 18, 'ink')
    ell(280, 612, 84, 14, 'frost')
    poly([(258, 612), (302, 612), (302, 562), (258, 562)], 'ink')
    poly([(262, 612), (298, 612), (298, 566), (262, 566)], 'cake')
    ell(298, 566, 24, 8, 'frost')
    ell(262, 566, 24, 8, 'frost')
    ell(280, 566, 26, 9, 'frost')
    for dx in (-20, -10, 0, 10, 20):
        x = 280 + dx
        st([(x, 570), (x, 546)], 'ink', 10)
        st([(x, 570), (x, 548)], 'candle', 6)
        ell(x, 540, 6, 10, 'ink')
        ell(x, 540, 4, 7, 'flame')
        ell(x, 540, 2, 3, 'flame2')

def man_jump():
    soft(846, 806, 140, 22, 'fl_b')
    out_ell(760, 800, 22, 14, 'blue', 5)
    out_ell(924, 806, 22, 14, 'blue', 5)
    # mid-jump bent legs
    st([(768, 700), (780, 760)], 'ink', 16)
    st([(896, 704), (900, 768)], 'ink', 16)
    st([(780, 760), (756, 786)], 'ink', 16)
    st([(900, 768), (930, 794)], 'ink', 16)
    # torso leaning
    poly([(734, 560), (862, 540), (884, 700), (742, 700)], 'ink')
    poly([(740, 562), (856, 544), (876, 694), (748, 694)], 'blue')
    poly([(800, 560), (856, 546), (872, 694), (820, 694)], 'blue2')
    # arms thrown up shock
    st([(748, 560), (704, 508)], 'ink', 16)
    st([(856, 548), (922, 500)], 'ink', 16)
    oe(700, 498, 18, 15, 'skin', 4)
    oe(930, 488, 18, 15, 'skin', 4)
    # head
    oe(810, 470, 46, 50, 'skin', 6)
    ell(760, 448, 30, 34, 'blue2')
    # mouth covered by hand
    ell(840, 500, 20, 16, 'skin')
    ell(842, 500, 20, 16, 'skin')
    # eyes huge worried
    oe(778, 468, 10, 11, 'white', 3)
    oe(838, 462, 10, 11, 'white', 3)
    ell(778, 470, 4, 5, 'ink')
    ell(838, 464, 4, 5, 'ink')
    st(qbez((760, 448), (774, 442), (790, 448), 8), 'ink', 4)
    st(qbez((822, 440), (838, 436), (852, 442), 8), 'ink', 4)
    # party hat
    phat(812, 420, 66, 64, 'gold', 'teal', 0.18, 11)
    # balloons trailing behind
    balloon(976, 420, 40, 50, 'red', 'red2', (912, 540), 0.5)
    balloon(1016, 330, 36, 46, 'teal', 'teal2', (928, 528), 0.7)

def kid_blower():
    soft(244, 954, 110, 16, 'fl_b')
    out_ell(196, 924, 20, 12, 'gold', 5)
    out_ell(300, 926, 20, 12, 'gold', 5)
    st([(208, 838), (206, 896)], 'ink', 13)
    st([(284, 838), (292, 898)], 'ink', 13)
    poly([(178, 750), (316, 750), (334, 908), (158, 908)], 'ink')
    poly([(186, 752), (308, 752), (324, 902), (170, 902)], 'green')
    poly([(250, 752), (308, 752), (320, 900), (250, 900)], 'lime')
    # head
    oe(246, 704, 40, 42, 'skin', 6)
    # puffed cheeks
    ell(214, 716, 12, 13, 'pink')
    ell(280, 716, 12, 13, 'pink')
    # wide eyes
    oe(224, 702, 8, 9, 'white', 3)
    oe(270, 702, 8, 9, 'white', 3)
    ell(224, 704, 4, 4, 'ink')
    ell(270, 704, 4, 4, 'ink')
    st(qbez((210, 682), (224, 676), (238, 682), 8), 'ink', 4)
    st(qbez((256, 682), (270, 676), (284, 682), 8), 'ink', 4)
    # party blower toward grandpa
    st([(256, 724), (322, 736)], 'ink', 10)
    st([(258, 724), (318, 735)], 'blow2' if 'blow2' in P else 'red', 6)
    # blower tongue uncurled
    poly([(322, 736), (336, 726), (388, 708), (364, 736), (398, 716)], 'ink')
    poly([(322, 736), (332, 728), (382, 710), (360, 734), (392, 718)], 'red2')
    # hat
    phat(246, 664, 56, 54, 'purple', 'gold', -0.1, 9)

def grandma():
    soft(800, 954, 110, 16, 'fl_b')
    out_ell(738, 932, 20, 12, 'purple', 5)
    out_ell(852, 934, 20, 12, 'purple', 5)
    st([(756, 862), (756, 910)], 'ink', 14)
    st([(834, 862), (844, 912)], 'ink', 14)
    poly([(704, 776), (886, 776), (894, 924), (694, 924)], 'ink')
    poly([(712, 780), (878, 780), (886, 918), (704, 918)], 'violet')
    poly([(760, 786), (820, 786), (828, 916), (752, 916)], 'purple')
    # head
    oe(794, 700, 44, 48, 'skin', 6)
    ell(846, 668, 30, 34, 'white')
    # bun
    oe(830, 664, 20, 24, 'white', 4)
    # glasses
    oe(764, 692, 14, 14, 'glass', 3)
    oe(824, 690, 14, 14, 'glass', 3)
    st([(778, 692), (810, 690)], 'ink', 3)
    # shush: finger to lips
    st([(752, 706), (758, 722)], 'skin', 12)
    oe(760, 724, 8, 9, 'skin', 3)
    ell(762, 722, 9, 6, 'ink')
    ell(760, 720, 6, 4, 'white')
    # worried-happy eyes
    oe(764, 692, 8, 9, 'white', 3)
    oe(824, 690, 8, 9, 'white', 3)
    ell(764, 694, 4, 4, 'ink')
    ell(824, 692, 4, 4, 'ink')
    st(qbez((748, 676), (762, 670), (776, 676), 8), 'ink', 4)
    st(qbez((808, 674), (822, 668), (836, 674), 8), 'ink', 4)
    # waving hand
    st([(868, 720), (900, 700)], 'ink', 12)
    oe(906, 694, 12, 11, 'skin', 3)
    # hat
    phat(794, 650, 66, 62, 'rose', 'gold', -0.14, 10)

def teen_peek():
    oe(512, 240, 52, 58, 'skin', 6)
    ell(540, 214, 34, 38, 'lime')
    # hands over mouth
    oe(498, 258, 18, 16, 'skin', 4)
    oe(528, 256, 18, 16, 'skin', 4)
    # eyes peeking
    oe(494, 232, 9, 10, 'white', 3)
    oe(530, 230, 9, 10, 'white', 3)
    ell(494, 234, 4, 5, 'ink')
    ell(530, 232, 4, 5, 'ink')
    st(qbez((482, 216), (494, 210), (506, 216), 8), 'ink', 4)
    st(qbez((518, 214), (530, 208), (542, 214), 8), 'ink', 4)
    # hat
    phat(512, 188, 60, 58, 'red', 'gold', 0.12, 10)

# ------------------------------------------------------------ confetti + gift
def confetti(g):
    cols = ['red', 'gold', 'teal', 'blue', 'rose', 'purple', 'lime', 'pink']
    # fall
    for i in range(150):
        x = g() * 1024
        y = 40 + g() * 820
        w = 5 + g() * 10
        c = cols[int(g() * len(cols))]
        # Keep facial expressions unobscured; celebration stays suspended around them.
        if ((330 < x < 704 and 280 < y < 560) or
                (100 < x < 210 and 475 < y < 580) or
                (748 < x < 865 and 420 < y < 520) or
                (200 < x < 290 and 665 < y < 750) or
                (740 < x < 844 and 650 < y < 750)):
            continue
        if g() < 0.35:
            oe(x, y, w * 0.55, w * 0.55, c, 2)
        elif g() < 0.6:
            rp = rotp([(-w, -w * 0.7), (w, -w * 0.7), (w * 0.7, w), (-w * 0.7, w)], x, y, g() * math.pi)
            poly(rp, 'ink'); poly(rotp([(-w * 0.6, -w * 0.44), (w * 0.6, -w * 0.44), (w * 0.44, w * 0.8), (-w * 0.44, w * 0.8)], x, y, g() * math.pi) if False else rotp([(-w * 0.6, -w * 0.44), (w * 0.6, -w * 0.44), (w * 0.7, w), (-w * 0.7, w)], x, y, g() * math.pi), c)
        else:
            st([(x, y), (x + w, y + w)], c, 4)
    # landed on grandpa
    for x, y, c in ((452, 596, 'gold'), (556, 640, 'teal'), (500, 660, 'rose'),
                    (396, 520, 'lime'), (600, 500, 'blue'), (470, 430, 'red'),
                    (540, 430, 'teal'), (512, 330, 'gold')):
        ell(x, y, 5, 3, c)


def giftbox():
    soft(768, 608, 60, 12, 'fl_b')
    poly([(700, 486), (792, 514), (764, 570), (676, 542)], 'ink')
    poly([(708, 492), (784, 516), (758, 562), (682, 538)], 'gift')
    st([(740, 500), (716, 556)], 'ribbon' if 'ribbon' in P else 'red', 8)
    st([(730, 524), (798, 548)], 'ribbon', 8)

# ------------------------------------------------------------ main
def main():
    background()
    rug()
    bunting()
    balloons()
    armchair()
    grandpa()
    woman_cake()
    man_jump()
    kid_blower()
    grandma()
    teen_peek()
    giftbox()
    g = lcg(0xC0FF33)
    confetti(g)
    out = downscale(cv)
    png = png_bytes(out, OUT, OUT)
    outdir = os.getenv('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, 'entry.png')
    with open(path, 'wb') as f:
        f.write(png)
    print('wrote', path, len(png), 'bytes')


if __name__ == '__main__':
    main()