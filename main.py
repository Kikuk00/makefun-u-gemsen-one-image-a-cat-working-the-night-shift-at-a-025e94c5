#!/usr/bin/env python3
"""MISO AT 3 A.M. - a cat cashier on the night shift. Stdlib only.
Renders at 2x (2048) with span-filled primitives, box-downsamples to 1024.
All drawing coordinates are in 1024-space; S scales them up.
"""
import math, os, struct, sys, zlib

S = 2
W = H = 1024 * S
buf = bytearray(W * H * 3)

def C(hexs):
    return (int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16))

def span(y, x0, x1, col):
    if y < 0 or y >= H: return
    x0 = max(0, x0); x1 = min(W - 1, x1)
    if x1 < x0: return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

def rect(x, y, w, h, col):
    x0, x1 = int(x * S), int((x + w) * S) - 1
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, x0, x1, col)

def rrect(x, y, w, h, r, col):
    for yy in range(int(y * S), int((y + h) * S)):
        cy = yy / S
        dy = max(y + r - cy, cy - (y + h - r), 0)
        inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0
        span(yy, int((x + inset) * S), int((x + w - inset) * S) - 1, col)

def ellipse(cx, cy, rx, ry, col):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        t = ((yy / S) - cy) / ry
        if abs(t) >= 1: continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, int((cx - dx) * S), int((cx + dx) * S), col)

def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)

def poly(pts, col):
    ys = [p[1] for p in pts]
    n = len(pts)
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        cy = yy / S
        xs = []
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= cy < y2) or (y2 <= cy < y1):
                xs.append(x1 + (cy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, int(xs[i] * S), int(xs[i + 1] * S), col)

def line(x1, y1, x2, y2, w, col):
    d = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(d / (w * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col)

def polyline(pts, w, col):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, col)

def arc(cx, cy, rx, ry, a0, a1, w, col):
    pts = []
    steps = 48
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polyline(pts, w, col)

def steam(cx, cy, h, col, w=9):
    pts = []
    for i in range(31):
        t = i / 30
        pts.append((cx + 14 * math.sin(t * 5.2), cy - h * t))
    polyline(pts, w, col)

FONT = {
 'A': ["01110","10001","10001","11111","10001","10001","10001"],
 'E': ["11111","10000","10000","11110","10000","10000","11111"],
 'H': ["10001","10001","10001","11111","10001","10001","10001"],
 'I': ["11111","00100","00100","00100","00100","00100","11111"],
 'M': ["10001","11011","10101","10101","10001","10001","10001"],
 'N': ["10001","11001","10101","10011","10001","10001","10001"],
 'O': ["01110","10001","10001","10001","10001","10001","01110"],
 'P': ["11110","10001","10001","11110","10000","10000","10000"],
 'Z': ["11111","00001","00010","00100","01000","10000","11111"],
 'S': ["01111","10000","10000","01110","00001","00001","11110"],
 '2': ["01110","10001","00001","00010","00100","01000","11111"],
 '3': ["11110","00001","00001","01110","00001","00001","11110"],
 '4': ["00010","00110","01010","10010","11111","00010","00010"],
 '0': ["01110","10001","10011","10101","11001","10001","01110"],
 '.': ["00000","00000","00000","00000","00000","01100","01100"],
 ' ': ["00000"] * 7,
}
def text(s, cx, y, cell, col):
    w = len(s) * 6 * cell - cell
    x = cx - w / 2
    for ch in s:
        g = FONT[ch]
        for r in range(7):
            for c in range(5):
                if g[r][c] == '1':
                    rect(x + c * cell, y + r * cell, cell + 0.6, cell + 0.6, col)
        x += 6 * cell

# ---------- palette ----------
WALL_T, WALL_B = C("#DFF3EC"), C("#BFE6D8")
TEAL, TEAL_D, TEAL_X = C("#0E7C86"), C("#0A5A63"), C("#073F47")
CREAM = C("#FFF6E3")
INK = C("#22303A")
NIGHT, NIGHT_D = C("#14295E"), C("#0B183C")
MOON = C("#FFE9A8")
CAT, CAT_D, CAT_L = C("#F59A3C"), C("#D97A22"), C("#FFC98A")
PINK, PINK_D = C("#FF9FB2"), C("#E86A86")
RED = C("#E23B3B")
WOOD, WOOD_D = C("#C98F55"), C("#9A683A")

def draw():
    # wall gradient
    for yy in range(0, 1024):
        t = yy / 1024
        col = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t) for i in range(3))
        rect(0, yy, 1024, 1, col)
    # teal stripe band behind shelves/counter line
    rect(0, 520, 1024, 14, TEAL)

    # fluorescent tubes + glow
    for tx in (120, 560):
        ellipse(tx + 170, 62, 210, 46, C("#FFFBD6"))
        rrect(tx, 34, 340, 26, 13, C("#FFFFFF"))
        rrect(tx, 34, 340, 10, 5, C("#E8F6FF"))
        rect(tx + 30, 12, 10, 24, INK); rect(tx + 300, 12, 10, 24, INK)

    # ---- night window (left): dark blue, moon, stars, OPEN neon ----
    rrect(36, 104, 300, 384, 22, TEAL_X)
    rrect(52, 120, 268, 352, 16, NIGHT)
    rrect(52, 330, 268, 142, 16, NIGHT_D)
    circle(258, 196, 44, MOON)
    circle(240, 184, 38, NIGHT)          # crescent bite
    for (x, y, r) in [(92,160,5),(140,140,4),(180,190,5),(110,240,4),
                      (290,290,4),(86,300,5),(160,280,4),(300,150,4)]:
        circle(x, y, r, C("#FFFFFF"))
    # distant rooftops silhouette
    poly([(52,472),(52,410),(120,410),(120,384),(196,384),(196,420),
          (262,420),(262,396),(320,396),(320,472)], C("#060F28"))
    for (x, y) in [(84,432),(150,404),(226,438),(288,420)]:
        rect(x, y, 14, 18, C("#FFD97A"))
    rect(180, 120, 10, 352, TEAL_X)
    # OPEN neon sign hanging in window
    line(96, 120, 118, 300, 4, INK); line(276, 120, 254, 300, 4, INK)
    rrect(88, 298, 196, 74, 16, C("#1B1140"))
    text("OPEN", 186, 314, 6.4, C("#FF5E8A"))
    text("24H", 186, 430, 5.0, C("#7FE7DC"))

    # ---- snack shelves (right background) ----
    rrect(664, 104, 324, 420, 18, TEAL_D)
    rrect(680, 120, 292, 388, 12, C("#EAF7F0"))
    packet_cols = ["#E23B3B","#F2C14E","#3E7CB1","#7A4E9E","#2FA36B","#F07D1E"]
    for row, sy in enumerate((150, 262, 374)):
        for i in range(6):
            x = 692 + i * 47
            col = C(packet_cols[(i + row * 2) % 6])
            rrect(x, sy, 38, 74, 6, col)
            rect(x, sy, 38, 12, C("#FFFFFF"))
            circle(x + 19, sy + 42, 12, CREAM)
            rect(x + 7, sy + 60, 24, 5, C("#FFFFFF"))
        rect(680, sy + 80, 292, 12, TEAL)
    # fridge glow strip under shelves
    rect(680, 486, 292, 8, C("#BFEFFF"))

    # ---- wall clock showing 3:00 (centre top) ----
    circle(500, 196, 84, TEAL_X)
    circle(500, 196, 72, CREAM)
    for a in range(0, 360, 30):
        r1, r2 = 56, 66
        line(500 + r1 * math.cos(math.radians(a)), 196 + r1 * math.sin(math.radians(a)),
             500 + r2 * math.cos(math.radians(a)), 196 + r2 * math.sin(math.radians(a)), 6, INK)
    line(500, 196, 500, 140, 10, INK)     # minute hand straight up
    line(500, 196, 548, 196, 13, RED)     # hour hand at 3
    circle(500, 196, 11, INK)


    # ================= THE CAT (centre, behind counter) =================
    cx, cy = 500, 520
    # tail curling up on the left, striped tip
    arc(318, 640, 66, 120, 90, 300, 40, CAT)
    arc(268, 548, 30, 44, 90, 280, 40, CAT_D)
    for (tx, ty) in [(252, 612), (258, 668), (282, 720)]:
        line(tx-18, ty, tx+20, ty-8, 12, CAT_D)
    # body / shirt
    ellipse(cx, 760, 205, 190, C("#FFFFFF"))
    # apron
    poly([(cx-150, 640), (cx+150, 640), (cx+178, 900), (cx-178, 900)], TEAL)
    poly([(cx+60, 640), (cx+150, 640), (cx+178, 900), (cx+96, 900)], TEAL_D)
    rect(cx-150, 640, 300, 18, TEAL_D)
    # apron pocket + pens
    rrect(cx-70, 800, 140, 84, 12, TEAL_D)
    rect(cx-46, 772, 12, 44, RED); rect(cx-24, 766, 12, 50, C("#F2C14E"))
    # name tag
    rrect(cx-140, 686, 128, 52, 10, CREAM)
    text("MISO", cx-76, 696, 4.4, TEAL_X)
    # ears (behind head)
    poly([(cx-168, cy-96), (cx-196, cy-252), (cx-52, cy-168)], CAT)
    poly([(cx+168, cy-96), (cx+196, cy-252), (cx+52, cy-168)], CAT)
    poly([(cx-158, cy-122), (cx-176, cy-218), (cx-84, cy-160)], PINK)
    poly([(cx+158, cy-122), (cx+176, cy-218), (cx+84, cy-160)], PINK)
    # head
    ellipse(cx, cy, 196, 176, CAT)
    ellipse(cx+96, cy+52, 104, 118, C("#EE8C30"))   # soft shade right
    ellipse(cx-34, cy-8, 158, 160, CAT)
    # muzzle / chin cream patch
    ellipse(cx, cy+96, 104, 72, CREAM)
    ellipse(cx-118, cy+66, 44, 34, C("#FFB27A"))     # cheeks blush base
    ellipse(cx+118, cy+66, 44, 34, C("#FFB27A"))
    # tabby stripes on forehead + cheeks
    for dx in (-64, -22, 22, 64):
        line(cx+dx, cy-168, cx+dx*0.82, cy-116, 15, CAT_D)
    for sgn in (-1, 1):
        line(cx+sgn*178, cy+6, cx+sgn*138, cy+18, 13, CAT_D)
        line(cx+sgn*172, cy+52, cx+sgn*134, cy+56, 13, CAT_D)
    # store cap (teal, between ears) + brim + paw logo
    arc(cx, cy-118, 132, 88, 180, 360, 64, TEAL)
    rrect(cx-168, cy-132, 336, 34, 17, TEAL_D)       # brim band
    ellipse(cx, cy-96, 176, 30, TEAL_X)              # brim shadow front
    ellipse(cx, cy-104, 176, 28, TEAL_D)
    circle(cx, cy-176, 30, CREAM)                    # logo disc
    ellipse(cx, cy-168, 13, 10, TEAL)                # paw pad
    for dx in (-17, -6, 6, 17):
        circle(cx+dx, cy-188, 6, TEAL)
    # tired half-closed eyes: heavy lids, bags, tiny pupils looking sideways
    for ex in (cx-76, cx+76):
        ellipse(ex, cy-6, 40, 34, C("#FFFFFF"))
        circle(ex+13, cy+2, 15, INK)                 # pupil glancing right (at till)
        circle(ex+18, cy-4, 5, C("#FFFFFF"))
        # heavy upper lid covering top half
        ellipse(ex, cy-34, 44, 30, CAT)
        arc(ex, cy-16, 42, 30, 180, 360, 9, CAT_D)   # lid line
        arc(ex, cy+34, 34, 16, 15, 165, 7, C("#C46A1E"))  # eye bag
    # droopy brows
    line(cx-116, cy-72, cx-44, cy-58, 11, CAT_D)
    line(cx+116, cy-72, cx+44, cy-58, 11, CAT_D)
    # nose + flat tired mouth
    poly([(cx-20, cy+62), (cx+20, cy+62), (cx, cy+84)], PINK_D)
    line(cx, cy+84, cx, cy+98, 7, INK)
    arc(cx-22, cy+92, 22, 14, 0, 140, 7, INK)
    arc(cx+22, cy+92, 22, 14, 40, 180, 7, INK)
    # whiskers
    for sgn in (-1, 1):
        for dy, tilt in ((-6, -16), (16, 0), (38, 16)):
            line(cx+sgn*66, cy+72+dy, cx+sgn*196, cy+72+dy+tilt, 6, C("#FFFFFF"))


    # ================= COUNTER (foreground) =================
    rect(0, 884, 1024, 140, TEAL_X)
    for x in range(40, 1024, 92):
        rect(x, 910, 8, 96, TEAL_D)
    rect(0, 852, 1024, 40, WOOD)                     # counter top
    rect(0, 852, 1024, 12, C("#E0AC72"))
    rect(0, 892, 1024, 8, WOOD_D)

    # cat arms over the counter: left paw flat (bored), right paw on scanner
    line(cx-168, 700, 322, 836, 62, CAT)
    ellipse(306, 846, 58, 30, CAT)
    for dx in (-30, 0, 30):
        line(306+dx, 830, 306+dx, 856, 6, CAT_D)     # toe lines
    line(cx+168, 700, 700, 800, 62, CAT)

    # coffee cup (left on counter) with steam - third coffee of the shift
    steam(150, 742, 74, C("#9FC6D8"), 11)
    steam(188, 742, 88, C("#9FC6D8"), 11)
    poly([(104, 852), (232, 852), (218, 756), (118, 756)], C("#FFFFFF"))
    poly([(110, 812), (226, 812), (222, 852), (114, 852)], RED)
    rect(110, 738, 116, 22, INK)
    circle(168, 786, 17, TEAL)
    ellipse(168, 790, 8, 6, CREAM)

    # instant-noodle cup waiting to be scanned (centre-left)
    poly([(392, 852), (496, 852), (484, 772), (404, 772)], C("#F2C14E"))
    rect(398, 756, 92, 20, RED)
    text("3 AM", 444, 800, 3.4, RED)

    # ---- till / register (right on counter) ----
    rrect(724, 700, 236, 152, 18, INK)
    rrect(742, 718, 200, 84, 12, C("#BFF2D9"))
    text("3.00", 842, 734, 7.0, TEAL_X)
    for i in range(4):
        for j in range(2):
            rrect(748 + i*50, 812 + j*22, 38, 14, 5, C("#3A4A56"))
    # receipt curling out of the top
    poly([(880, 700), (934, 700), (942, 612), (896, 596), (884, 648)], C("#FFFFFF"))
    for yy in (630, 652, 674):
        line(896, yy, 930, yy-6, 6, C("#B9CBD6"))
    # scanner in cat's right paw, red beam onto a tuna can
    poly([(626, 764), (572, 796), (646, 796)], C("#FF8A8A"))  # beam onto can
    rrect(612, 712, 100, 56, 16, INK)
    rect(612, 726, 26, 34, RED)                      # scanner window faces the can
    ellipse(676, 782, 50, 27, CAT)                   # paw gripping scanner
    for dx in (-24, 0, 24):
        line(676+dx, 766, 676+dx, 790, 6, CAT_D)
    # scanner beep sparkles where the beam lands
    for (sx, sy) in [(548, 778), (664, 772), (606, 756)]:
        line(sx - 12, sy, sx + 12, sy, 6, RED)
        line(sx, sy - 12, sx, sy + 12, 6, RED)
    # tuna can being scanned
    rrect(560, 792, 96, 60, 10, C("#3E7CB1"))
    ellipse(608, 792, 48, 13, C("#D7E6F0"))
    rect(560, 814, 96, 16, C("#FFFFFF"))
    for i in range(7):
        rect(574 + i*11, 816, 4, 12, INK)            # barcode
    circle(608, 842, 9, PINK_D)                      # tiny fish dot

def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3; r1 = (2 * y + 1) * W * 3; o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x; j = o + 3 * x
            out[j]     = (buf[i0] + buf[i0+3] + buf[i1] + buf[i1+3]) >> 2
            out[j + 1] = (buf[i0+1] + buf[i0+4] + buf[i1+1] + buf[i1+4]) >> 2
            out[j + 2] = (buf[i0+2] + buf[i0+5] + buf[i1+2] + buf[i1+5]) >> 2
    return bytes(out)

def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y*3072:(y+1)*3072] for y in range(1024))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    draw()
    write_png(out, downsample())
