#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted robot hoists its lopsided first sourdough.
Pure-stdlib flat-shape rasterizer with 2x supersampling; writes 1024x1024 PNG.
"""
import math, os, struct, zlib

SS = 2
W = H = 1024
SW, SH = W * SS, H * SS
px = bytearray(SW * SH * 3)

def C(hexs):
    return tuple(int(hexs[i:i+2], 16) for i in (0, 2, 4))

def blend_span(y, x0, x1, col, a=1.0):
    if y < 0 or y >= SH: return
    x0 = max(0, int(x0)); x1 = min(SW - 1, int(x1))
    if x1 < x0: return
    r, g, b = col
    base = y * SW * 3
    if a >= 0.999:
        px[base + x0*3: base + (x1+1)*3] = bytes((r, g, b)) * (x1 - x0 + 1)
    else:
        ia = 1.0 - a
        for x in range(x0, x1 + 1):
            i = base + x * 3
            px[i]   = int(px[i]   * ia + r * a)
            px[i+1] = int(px[i+1] * ia + g * a)
            px[i+2] = int(px[i+2] * ia + b * a)

def rect(x, y, w, h, col, a=1.0):
    for yy in range(int(y*SS), int((y+h)*SS)):
        blend_span(yy, x*SS, (x+w)*SS - 1, col, a)

def ellipse(cx, cy, rx, ry, col, a=1.0, rot=0.0):
    # scanline fill of a (possibly rotated) ellipse in 1024-space coords
    ca, sa = math.cos(rot), math.sin(rot)
    ext = math.sqrt((rx*ca)**2 + (ry*sa)**2)
    exty = math.sqrt((rx*sa)**2 + (ry*ca)**2)
    for yy in range(int((cy-exty)*SS), int((cy+exty)*SS) + 1):
        dy = (yy + 0.5) / SS - cy
        # solve quadratic for dx extent at this dy
        # ((dx*ca+dy*sa)/rx)^2 + ((-dx*sa+dy*ca)/ry)^2 = 1
        A = (ca/rx)**2 + (sa/ry)**2
        B = 2 * dy * (ca*sa/rx**2 - sa*ca/ry**2)
        Cc = (dy*sa/rx)**2 + (dy*ca/ry)**2 - 1
        disc = B*B - 4*A*Cc
        if disc < 0: continue
        sq = math.sqrt(disc)
        dx0 = (-B - sq) / (2*A); dx1 = (-B + sq) / (2*A)
        blend_span(yy, (cx+dx0)*SS, (cx+dx1)*SS, col, a)

def circle(cx, cy, r, col, a=1.0):
    ellipse(cx, cy, r, r, col, a)

def poly(pts, col, a=1.0):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)*SS), int(max(ys)*SS) + 1):
        y = (yy + 0.5) / SS
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i+1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            blend_span(yy, nodes[i]*SS, nodes[i+1]*SS, col, a)

def rrect(x, y, w, h, r, col, a=1.0):
    rect(x + r, y, w - 2*r, h, col, a)
    rect(x, y + r, w, h - 2*r, col, a)
    for cx, cy in ((x+r, y+r), (x+w-r, y+r), (x+r, y+h-r), (x+w-r, y+h-r)):
        circle(cx, cy, r, col, a)

def line(x1, y1, x2, y2, w, col, a=1.0):
    steps = max(2, int(math.hypot(x2-x1, y2-y1) / max(1.5, w*0.14)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2-x1)*t, y1 + (y2-y1)*t, w/2, col, a)

def arc(cx, cy, rx, ry, a0, a1, w, col, a=1.0):
    steps = 60
    prev = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        p = (cx + rx*math.cos(t), cy + ry*math.sin(t))
        if prev: line(prev[0], prev[1], p[0], p[1], w, col, a)
        prev = p

def blob(cx, cy, r, col, a=1.0, seed=1):
    # irregular flour patch: overlapping circles on a wobbly ring
    circle(cx, cy, r*0.72, col, a)
    for i in range(9):
        t = i / 9 * math.tau
        wob = 0.62 + 0.30 * math.sin(seed * 3.1 + i * 2.39)
        circle(cx + r*wob*math.cos(t), cy + r*0.8*wob*math.sin(t), r*0.42, col, a)

# ---------- palette ----------
CREAM   = C("fff3dd"); WALL_T = C("f9dcab"); WALL_B = C("efb47e")
WOOD    = C("b06a38"); WOOD_D = C("8a4f27"); WOOD_L = C("cd8a4e")
TEAL    = C("2e8f86"); TEAL_D = C("1f6a64"); TEAL_L = C("57b8ac")
FACE    = C("22303e"); GLOW   = C("ffc94d"); GLOW_L = C("ffe9a8")
CRUST   = C("c97a2e"); CRUST_D = C("9c5518"); CRUST_L = C("eda94e")
DOUGH   = C("f6ddae"); WHITE  = C("ffffff"); FLOUR  = C("fffaf0")
APRON   = C("fdf6e9"); PINK   = C("f2a18e"); RED    = C("c94f3d")
SHADOW  = C("7a3f1d")

def background():
    for yy in range(SH):
        t = yy / SH
        col = tuple(int(WALL_T[i] + (WALL_B[i]-WALL_T[i]) * t) for i in range(3))
        blend_span(yy, 0, SW-1, col)
    # soft sun glow upper left + arch window
    ellipse(185, 300, 250, 300, C("ffe9bd"), 0.55)
    rrect(62, 120, 210, 330, 100, C("fff0c8"))
    rrect(62, 120, 210, 330, 100, C("ffffff"), 0.0)
    rect(160, 120, 12, 330, WOOD_L); rect(62, 282, 210, 12, WOOD_L)
    circle(128, 205, 34, C("ffd76e"))
    # shelf right with jars (kept sparse)
    rect(742, 300, 238, 16, WOOD)
    rect(758, 316, 14, 34, WOOD_D); rect(946, 316, 14, 34, WOOD_D)
    for jx, jc, jh in ((772, C("d96c4f"), 74), (842, C("7fae7a"), 58), (908, C("e3b34e"), 84)):
        rrect(jx, 300-jh, 52, jh, 12, jc)
        rect(jx+4, 300-jh-12, 44, 14, WOOD_D)
        ellipse(jx+16, 300-jh+22, 8, 16, WHITE, 0.35)
    # warm glow where a lamp would hang (kept uncluttered)
    ellipse(880, 150, 130, 90, GLOW, 0.14)
    # bunting across top
    arc(512, -160, 620, 300, math.radians(28), math.radians(152), 5, WOOD_D, 0.7)
    cols = [RED, TEAL, GLOW, C("7fae7a"), C("d96c4f")]
    for i in range(9):
        t = math.radians(38 + i*13)
        x = 512 + 620*math.cos(t); y = -160 + 300*math.sin(t)
        poly([(x-26, y), (x+26, y), (x, y+52)], cols[i % len(cols)], 0.92)
    # counter
    rect(0, 812, 1024, 212, WOOD)
    rect(0, 812, 1024, 26, WOOD_L)
    for gy in (880, 940, 995):
        rect(0, gy, 1024, 5, WOOD_D, 0.45)
    ellipse(470, 838, 330, 34, SHADOW, 0.28)

def flour_bag():
    # tipped-over flour bag, right of robot, spill in front
    poly([(792, 812), (812, 668), (922, 646), (952, 812)], C("e8d3ac"))
    poly([(812, 668), (922, 646), (934, 700), (824, 724)], C("d9bd8a"))
    ellipse(872, 742, 46, 34, C("fffaf0"))           # label patch
    arc(872, 742, 30, 20, math.radians(200), math.radians(340), 7, CRUST)
    line(848, 756, 896, 756, 7, CRUST)
    blob(772, 818, 62, FLOUR, 0.95, seed=4)          # spill pile
    blob(700, 832, 40, FLOUR, 0.9, seed=7)
    for fx, fy, fr in ((640, 852, 13), (596, 838, 9), (828, 852, 11), (880, 836, 8)):
        circle(fx, fy, fr, FLOUR, 0.85)
    # little flour footprints trailing left
    for i, (fx, fy) in enumerate(((300, 856), (238, 878), (176, 862), (118, 884))):
        ellipse(fx, fy, 20, 12, FLOUR, 0.75, rot=0.5 if i % 2 else -0.4)

def loaf_and_board():
    # board, tilted: right side drooping down, ends clearly visible
    tilt = 0.09
    bx, by = 512, 342
    def R(x, y):
        dx, dy = x-bx, y-by
        return (bx + dx*math.cos(tilt) - dy*math.sin(tilt),
                by + dx*math.sin(tilt) + dy*math.cos(tilt))
    board = [R(168, 326), R(856, 326), R(856, 364), R(168, 364)]
    poly([(x, y+16) for x, y in board], SHADOW, 0.22)
    poly(board, WOOD_L)
    poly([R(168, 348), R(856, 348), R(856, 364), R(168, 364)], WOOD)
    for gx in (260, 440, 620):
        p1, p2 = R(gx, 336), R(gx+110, 336)
        line(p1[0], p1[1], p2[0], p2[1], 5, WOOD_D, 0.45)
    # --- the lopsided loaf: tall proud dome on the left, sagging right ---
    ellipse(496, 246, 272, 142, CRUST_D, rot=0.07)   # dark crust rim
    ellipse(488, 236, 268, 140, CRUST, rot=0.07)
    ellipse(386, 196, 168, 104, CRUST, rot=-0.08)    # proud high left shoulder
    ellipse(410, 168, 150, 76, CRUST_L, rot=-0.05)   # lit crown
    ellipse(392, 148, 96, 44, C("f7c46a"), rot=-0.04)
    # sagging right cheek drooping over the board edge
    ellipse(754, 306, 82, 76, CRUST, rot=0.3)
    ellipse(786, 356, 50, 58, CRUST, rot=0.15)
    ellipse(798, 408, 28, 38, CRUST_L)                # drip of dough
    circle(800, 448, 13, CRUST_L)
    ellipse(736, 282, 58, 40, CRUST_L, rot=0.4)
    # darker baked band along the slumped bottom
    poly([R(268,326), R(756,326), R(716,292), R(316,292)], C("b96a24"), 0.38)
    # board front edge redrawn over the loaf's belly so the hoist reads
    poly([R(168,340), R(856,340), R(856,364), R(168,364)], WOOD_L)
    poly([R(168,354), R(856,354), R(856,364), R(168,364)], WOOD)
    ellipse(798, 408, 28, 38, CRUST_L)                # dough drip hangs past board
    circle(800, 448, 13, CRUST_L)
    # scoring slashes (pale, opening like a grin)
    for sx, sy, sr in ((350, 178, 0.5), (478, 156, 0.42), (600, 182, 0.55)):
        ellipse(sx, sy, 60, 16, DOUGH, rot=sr)
        ellipse(sx, sy-5, 50, 9, C("fff0cd"), rot=sr)
    # light flour dusting on crust
    blob(322, 150, 34, FLOUR, 0.45, seed=2)
    blob(628, 156, 28, FLOUR, 0.38, seed=5)

def robot():
    cx = 470
    # ---- arms first (behind board, raised high, straining) ----
    for sx, hx, hy in ((cx-138, 252, 356), (cx+138, 700, 416)):
        ex = (sx + hx)/2 + (-46 if sx < cx else 52); ey = (700 + hy)/2 + 30
        line(sx, 700, ex, ey, 52, TEAL_D)             # upper arm
        line(ex, ey, hx, hy, 44, TEAL)                # forearm
        circle(ex, ey, 30, TEAL_L)                    # elbow joint
        circle(hx, hy, 34, C("f4c95d"))               # mitten hand gripping board
        for fx in (-20, 0, 20):
            circle(hx+fx, hy-26, 13, C("f4c95d"))     # fingers over the edge
    # ---- body ----
    rrect(cx-150, 656, 300, 210, 70, TEAL)
    rrect(cx-150, 656, 300, 60, 30, TEAL_L, 0.55)
    ellipse(cx, 872, 150, 26, TEAL_D)                 # base rim
    # apron
    poly([(cx-104, 688), (cx+104, 688), (cx+128, 862), (cx-128, 862)], APRON)
    # red gingham checks so the white flour pops against the apron
    for gx in range(-96, 97, 32):
        poly([(cx+gx, 690), (cx+gx+14, 690), (cx+gx+18, 860), (cx+gx+2, 860)], RED, 0.34)
    for gy in (724, 772, 820):
        rect(cx-110, gy, 220, 13, RED, 0.26)
    rect(cx-104, 688, 208, 20, C("f3e3c2"))
    line(cx-104, 700, cx-150, 664, 16, APRON)         # straps
    line(cx+104, 700, cx+150, 664, 16, APRON)
    rrect(cx-58, 776, 116, 64, 14, C("f3e3c2"))       # pocket
    line(cx-58, 792, cx+58, 792, 6, C("ddc491"))
    # flour all over the apron: soft puffs + handprint
    blob(cx-48, 748, 46, FLOUR, 0.92, seed=3)
    blob(cx+64, 822, 38, FLOUR, 0.9, seed=6)
    blob(cx+30, 716, 26, FLOUR, 0.85, seed=8)
    circle(cx-78, 818, 17, FLOUR, 0.95)               # handprint palm
    for i, fx in enumerate((-24, -8, 8, 24)):
        ellipse(cx-78+fx, 792 - (10 if i in (1, 2) else 0), 7, 14, FLOUR, 0.95)
    # chest light peeking above apron
    circle(cx, 672, 13, GLOW); circle(cx, 672, 7, GLOW_L)
    # ---- neck + head ----
    rect(cx-42, 622, 84, 48, TEAL_D)
    # ears / side dials
    circle(cx-196, 512, 40, TEAL_D); circle(cx-196, 512, 22, C("f4c95d"))
    circle(cx+196, 512, 40, TEAL_D); circle(cx+196, 512, 22, C("f4c95d"))
    rrect(cx-198, 386, 396, 262, 96, TEAL)            # head shell
    rrect(cx-198, 386, 396, 90, 45, TEAL_L, 0.6)
    rrect(cx-160, 420, 320, 196, 76, FACE)            # face screen
    # flour dusted across face + shell (the lost fight)
    blob(cx-138, 446, 38, FLOUR, 0.92, seed=11)
    blob(cx+142, 602, 34, FLOUR, 0.9, seed=13)
    blob(cx+158, 414, 36, FLOUR, 0.88, seed=15)
    blob(cx-172, 604, 30, FLOUR, 0.85, seed=17)
    for fx, fy, fr in ((cx-60, 436, 9), (cx+84, 452, 7), (cx-142, 540, 8), (cx+40, 612, 7)):
        circle(fx, fy, fr, FLOUR, 0.9)
    # rosy cheeks under the flour
    ellipse(cx-104, 556, 34, 20, PINK, 0.75)
    ellipse(cx+104, 556, 34, 20, PINK, 0.75)
    # eyes: left wide & glowing, right squinting with pride
    ellipse(cx-72, 500, 40, 46, GLOW, 0.35)           # glow halo
    ellipse(cx-72, 500, 27, 34, GLOW)
    ellipse(cx-72, 500, 15, 20, GLOW_L)
    circle(cx-80, 486, 8, WHITE)
    arc(cx+76, 508, 38, 30, math.radians(195), math.radians(345), 17, GLOW)  # squint
    arc(cx+76, 508, 38, 30, math.radians(210), math.radians(330), 8, GLOW_L)
    # proud brows: left raised, right smug-slanted
    arc(cx-72, 446, 36, 22, math.radians(200), math.radians(335), 11, GLOW_L)
    line(cx+38, 452, cx+112, 438, 11, GLOW_L)
    # big hopeful grin, slightly lopsided like the loaf
    arc(cx+4, 548, 58, 44, math.radians(15), math.radians(160), 15, GLOW_L)
    poly([(cx-38, 566), (cx+52, 560), (cx+30, 596), (cx-14, 598)], C("8a3b2e"))
    poly([(cx-38, 566), (cx+52, 560), (cx+46, 576), (cx-30, 580)], WHITE)  # teeth
    ellipse(cx+8, 592, 24, 10, PINK)                  # tongue tip
    # flour handprint stamped on the head shell, proof of the fight
    circle(cx+168, 512, 15, FLOUR, 0.9)
    for i, fx in enumerate((-20, -7, 7, 20)):
        ellipse(cx+168+fx, 486 - (8 if i in (1, 2) else 0), 6, 12, FLOUR, 0.9)
    # flour dust motes floating around the hero
    for fx, fy, fr in ((210, 470, 8), (252, 560, 6), (716, 520, 7), (752, 620, 9),
                       (300, 392, 6), (668, 448, 6), (180, 660, 7), (800, 470, 6)):
        circle(fx, fy, fr, FLOUR, 0.8)

def main():
    background()
    flour_bag()
    robot()            # arms + body + face
    loaf_and_board()   # board & loaf on top, hands tucked under its edge
    # redraw fingertips over board edge so the grip reads
    for hx, hy in ((252, 356), (700, 416)):
        circle(hx, hy, 32, C("f4c95d"))
        for fx in (-20, 0, 20):
            circle(hx+fx, hy-34, 13, C("f4c95d"))
    # downsample 2x
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = ((y*SS) * SW + x*SS) * 3
            j = (y * W + x) * 3
            for k in range(3):
                out[j+k] = (px[i+k] + px[i+3+k] + px[i+SW*3+k] + px[i+SW*3+3+k]) // 4
    raw = b"".join(b"\x00" + bytes(out[y*W*3:(y+1)*W*3]) for y in range(H))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "entry.png"), "wb") as f:
        f.write(png)

if __name__ == "__main__":
    main()
