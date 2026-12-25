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
    # Padded wings frame the smaller head; rolled arms sit beside the lap.
    for x, angle in ((337, -0.12), (687, 0.12)):
        oe(x, 455, 43, 139, 'chair3', 7, angle)
        ell(x, 470, 25, 109, 'chair', angle)
    for x in (295, 729):
        oe(x, 730, 35, 117, 'chair', 7)
        oe(x, 626, 39, 35, 'chair3', 7)
        ell(x, 627, 21, 18, 'chair2')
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
    soft(512, 530, 132, 85, 'ink', 0.14)
    # Small skin ears, white tufts above them; head stays inside chair wings.
    for x in (396, 634):
        oe(x, 459, 12, 21, 'skin', 4)
        st(qbez((x-3, 450), (x+5, 459), (x-2, 468)), 'skin3', 3)
    oe(515, 445, 105, 116, 'skin', 6, -0.10)
    ell(550, 473, 55, 69, 'skin2', -0.1)
    ell(485, 369, 42, 18, 'cake', -0.15)
    for x, y in ((411, 413), (407, 431), (619, 405), (623, 424)):
        oe(x, y, 15, 16, 'hair', 3)
        st([(x-5, y-4), (x+3, y+5)], 'hair2', 2)
    # Separate closed-eye arcs and slipped, askew spectacles.
    for x, y in ((468, 428), (554, 418)):
        st(qbez((x-19, y), (x, y+15), (x+19, y-2)), 'ink', 5)
        st(qbez((x-18, y-20), (x, y-29), (x+18, y-22)), 'hair', 7)
        oe(x, y+33, 28, 23, 'glass', 3)
        ell(x, y+33, 24, 19, 'skin2')
        st([(x-14, y+32), (x-5, y+24)], 'white', 3)
    st(qbez((497, 461), (510, 443), (525, 451)), 'glass', 5)
    st([(436, 460), (410, 448)], 'glass', 4)
    st([(586, 451), (618, 438)], 'glass', 4)
    # Open mouth below two bushy, rounded moustache lobes.
    oe(516, 531, 12, 18, 'ink', 2)
    ell(519, 538, 6, 5, 'rose2')
    for x, angle in ((481, -0.23), (546, 0.16)):
        oe(x, 505, 33, 21, 'hair', 4, angle)
        for dx in (-14, 0, 14):
            st(qbez((x+dx-4, 504), (x+dx, 510), (x+dx+4, 513)), 'hair2', 2)
    oe(513, 481, 20, 16, 'skin2', 4)
    oe(539, 541, 15, 15, 'lens', 2)
    ell(534, 536, 4, 4, 'white')
    phat(512, 338, 84, 76, 'rose', 'gold', -0.20, 14)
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
    # Figure behind the raised cake, with face above and bent arms below plate.
    soft(147, 820, 89, 18, 'fl_b')
    for x in (108, 180):
        st([(x, 750), (x-5, 804)], 'ink', 19)
        st([(x, 750), (x-5, 804)], 'skin2', 11)
        oe(x-10, 813, 24, 12, 'red', 5)
    st([(136, 443), (141, 480)], 'ink', 27)
    st([(136, 443), (141, 480)], 'skin', 17)
    dress = qbez((73, 514), (80, 470), (139, 475))
    dress += qbez((139, 475), (202, 471), (216, 519))[1:]
    dress += [(225, 756)] + qbez((225, 756), (143, 775), (62, 754))[1:]
    form(dress, 'rose', 6)
    poly([(158, 485), (204, 508), (218, 750), (161, 760)], 'rose2')
    for arm in ([(85, 523), (48, 650), (111, 656)],
                [(201, 523), (255, 676), (274, 650)]):
        st(arm, 'ink', 25)
        st(arm, 'skin', 15)
    oe(136, 401, 41, 48, 'skin', 6)
    ell(107, 377, 13, 25, 'rose2', 0.3)
    for x, y in ((117, 399), (155, 397)):
        oe(x, y, 9, 11, 'white', 3)
        ell(x+2, y+2, 4, 5, 'ink')
        st(qbez((x-10, y-22), (x, y-29), (x+10, y-24)), 'ink', 4)
    oe(137, 426, 10, 13, 'ink', 2)
    phat(136, 357, 60, 58, 'teal', 'gold', -0.28, 10)
    oe(111, 653, 17, 12, 'skin', 3)
    oe(274, 650, 17, 12, 'skin', 3)
    # Large three-tier silhouette, wholly above the lowered child's hat.
    oe(190, 641, 123, 14, 'frost', 4)
    for top, bottom, radius in ((590, 633, 112), (547, 588, 86), (511, 545, 60)):
        form([(190-radius, top), (190+radius, top),
              (190+radius, bottom), (190-radius, bottom)], 'cake', 3)
        ell(190, bottom-2, radius, 7, 'frost2')
        st([(195-radius, bottom-14), (185+radius, bottom-14)], 'rose3', 5)
        oe(190, top, radius, 10, 'frost', 3)
        for dx, length in ((-0.78, 13), (-0.35, 19), (0.1, 12), (0.62, 17)):
            x = 190 + radius*dx
            st([(x, top+3), (x, top+length)], 'frost', 10)
    for x in (146, 168, 190, 212, 234):
        st([(x, 508), (x, 484)], 'ink', 10)
        st([(x, 508), (x, 484)], 'candle', 6)
        st([(x-2, 500), (x+2, 495)], 'white', 2)
        st([(x, 482), (x, 478)], 'ink', 2)
        oe(x, 471, 6, 11, 'flame', 2)
        ell(x, 474, 3, 6, 'flame2')

def man_jump():
    soft(846, 806, 140, 22, 'fl_b')
    out_ell(760, 800, 22, 14, 'blue', 5)
    out_ell(924, 806, 22, 14, 'blue', 5)
    # mid-jump bent legs
    st([(768, 700), (780, 760)], 'ink', 16)
    st([(896, 704), (900, 768)], 'ink', 16)
    st([(780, 760), (756, 786)], 'ink', 16)
    st([(900, 768), (930, 794)], 'ink', 16)
    # Neck and curved shoulders connect head, raised arms and bent legs.
    st([(810, 511), (810, 554)], 'ink', 28)
    st([(810, 511), (810, 554)], 'skin', 18)
    torso = qbez((740, 582), (735, 544), (789, 546))
    torso += qbez((789, 546), (852, 522), (866, 558))[1:]
    torso += [(880, 696), (748, 696)]
    form(torso, 'blue', 6)
    poly([(810, 548), (856, 546), (872, 690), (820, 690)], 'blue2')
    for arm in ([(750, 562), (721, 553), (700, 498)],
                [(855, 551), (890, 536), (930, 488)]):
        st(arm, 'ink', 24)
        st(arm, 'skin', 14)
    for x, y in ((750, 565), (857, 553)):
        oe(x, y, 18, 23, 'blue', 4)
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
    # Lowered figure leaves every cake tier and candle unobstructed.
    soft(244, 967, 94, 14, 'fl_b')
    for x in (211, 282):
        st([(x, 900), (x, 947)], 'ink', 22)
        st([(x, 900), (x, 947)], 'khaki', 13)
        oe(x-6, 954, 20, 12, 'gold', 5)
    st([(246, 802), (246, 835)], 'ink', 25)
    st([(246, 802), (246, 835)], 'skin', 15)
    torso = qbez((184, 855), (186, 815), (246, 824))
    torso += qbez((246, 824), (301, 813), (307, 853))[1:]
    torso += [(308, 906), (183, 906)]
    form(torso, 'green', 5)
    poly([(250, 827), (293, 836), (302, 900), (250, 900)], 'lime')
    for arm in ([(191, 845), (174, 886), (205, 894)],
                [(298, 845), (318, 823), (302, 793)]):
        st(arm, 'ink', 22)
        st(arm, 'skin', 13)
    oe(205, 894, 12, 10, 'skin', 3)
    oe(302, 793, 11, 10, 'skin', 3)
    oe(246, 770, 40, 42, 'skin', 6)
    ell(214, 782, 12, 13, 'pink')
    ell(280, 782, 12, 13, 'pink')
    for x in (224, 270):
        oe(x, 768, 8, 9, 'white', 3)
        ell(x, 770, 4, 4, 'ink')
        st(qbez((x-14, 748), (x, 742), (x+14, 748)), 'ink', 4)
    st([(256, 790), (322, 802)], 'ink', 10)
    st([(258, 790), (318, 801)], 'red', 6)
    poly([(322, 802), (336, 792), (388, 774), (364, 802), (398, 782)], 'ink')
    poly([(322, 802), (332, 794), (382, 776), (360, 800), (392, 784)], 'red2')
    phat(246, 730, 56, 54, 'purple', 'gold', -0.1, 9)

def grandma():
    soft(800, 954, 110, 16, 'fl_b')
    out_ell(738, 932, 20, 12, 'purple', 5)
    out_ell(852, 934, 20, 12, 'purple', 5)
    for leg in ([(756, 895), (749, 925)], [(834, 895), (847, 927)]):
        st(leg, 'ink', 21)
        st(leg, 'skin2', 13)
    st([(794, 742), (794, 778)], 'ink', 29)
    st([(794, 742), (794, 778)], 'skin', 19)
    dress = qbez((710, 804), (710, 763), (760, 767))
    dress += qbez((760, 767), (864, 754), (878, 801))[1:]
    dress += [(889, 906)] + qbez((889, 906), (796, 929), (701, 905))[1:]
    form(dress, 'violet', 6)
    poly([(760, 780), (820, 780), (828, 916), (752, 916)], 'purple')
    for arm in ([(725, 789), (716, 759), (756, 722)],
                [(864, 789), (907, 756), (906, 694)]):
        st(arm, 'ink', 23)
        st(arm, 'skin', 14)
    oe(725, 791, 16, 22, 'violet', 4)
    oe(864, 791, 16, 22, 'violet', 4)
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
    # Waving hand at the end of the connected raised arm.
    oe(906, 694, 12, 11, 'skin', 3)
    # hat
    phat(794, 650, 66, 62, 'rose', 'gold', -0.14, 10)

def teen_peek():
    st([(512, 286), (512, 314)], 'ink', 24)
    st([(512, 286), (512, 314)], 'skin', 15)
    shoulders = qbez((449, 329), (451, 303), (484, 307))
    shoulders += qbez((484, 307), (563, 296), (574, 329))[1:]
    form(shoulders + [(574, 339), (450, 339)], 'lime', 4)
    for arm in ([(461, 323), (470, 283), (498, 258)],
                [(561, 321), (550, 281), (528, 256)]):
        st(arm, 'ink', 17)
        st(arm, 'skin', 10)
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
                (65 < x < 315 and 455 < y < 660) or
                (88 < x < 183 and 345 < y < 455) or
                (748 < x < 865 and 420 < y < 520) or
                (200 < x < 290 and 725 < y < 815) or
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
    teen_peek()
    grandpa()
    woman_cake()
    man_jump()
    kid_blower()
    grandma()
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