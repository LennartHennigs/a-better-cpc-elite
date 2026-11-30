#!/usr/bin/env python3
"""Model of an arithmetic line clip for the Spectrum-style line routine (HL, DE, C), checked against the ideal clip.

usage: python3 -I tools/clip_model.py
The line routine takes two points as magnitudes from the centre of the view (H = x1, L = y1, D = x2, E = y2) and sign bits in C (0 y1, 1 x1, 2 y2, 3 x2; a set y sign is below the
centre, a set x sign left of it). This model works on signed centre-relative integers and clips to the view proper, |x| <= 119 and |y| <= 63 (240 x 127 pixels): while a point lies
beyond an edge it moves that point onto the edge along the line, with the second coordinate found from the ratio of the increments in 8.8 fixed point times the excess over the
edge (a 16-bit ratio and a 16-bit shift; an 8-bit shift saturates and is wrong for far points), then the test starts again. It is the idea of the clipper that Elite 3 has at the stock
address of the routine (docs/_elite3_novosibirsk.md), written independently. Result on 600 random lines: every clipped end lies within 1.5 pixels of the ideal line and the lines
that are rejected are exactly the ones the ideal clip rejects. Z80 version: `ddClipLine` in src/elite128/direct_draw.asm (branch direct-draw), four half-plane clips with a 7-fraction-bit rounded ratio, 474 bytes with data and 800 of
800 test lines on the ideal line (the estimate of about 300 bytes was wrong; the saving needs the stock clip code, about 550 bytes, to be deleted: docs/_todo_notes.md).
"""
import random

LX, LY = 119, 63


def signed(h, l, d, e, c):
    return [-h if c & 2 else h, l if c & 1 else -l], [-d if c & 8 else d, e if c & 4 else -e]


def beyond(p):
    return abs(p[0]) > LX or abs(p[1]) > LY


def clip(p, q):
    """the clipped ends of the segment p-q (lists [x, y]), or None when no part of it is on the view"""
    p, q = list(p), list(q)
    for _ in range(10):
        if not beyond(p) and not beyond(q):
            return p, q
        if (p[1] > LY and q[1] > LY) or (p[1] < -LY and q[1] < -LY) or (p[0] > LX and q[0] > LX) or (p[0] < -LX and q[0] < -LX):
            return None
        dx, dy = abs(q[0] - p[0]), abs(q[1] - p[1])
        if abs(q[1]) > LY or abs(p[1]) > LY:        # y first, as the Elite 3 routine does
            o, i = (q, p) if abs(q[1]) > LY else (p, q)
            shift = ((abs(o[1]) - LY) * min((dx << 8) // max(dy, 1), 0xFFFF)) >> 8
            o[0] += (1 if i[0] >= o[0] else -1) * shift
            o[1] = LY if o[1] > 0 else -LY
        else:
            o, i = (q, p) if abs(q[0]) > LX else (p, q)
            shift = ((abs(o[0]) - LX) * min((dy << 8) // max(dx, 1), 0xFFFF)) >> 8
            o[1] += (1 if i[1] >= o[1] else -1) * shift
            o[0] = LX if o[0] > 0 else -LX
    return None


def ideal(p, q):
    """Liang-Barsky against |x| <= 119, |y| <= 63"""
    t0, t1 = 0.0, 1.0
    dx, dy = q[0] - p[0], q[1] - p[1]
    for pp, qq in ((-dx, p[0] + LX), (dx, LX - p[0]), (-dy, p[1] + LY), (dy, LY - p[1])):
        if pp == 0:
            if qq < 0:
                return None
        else:
            t = qq / pp
            if pp < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
    return None if t0 > t1 else True


def distance(pt, p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = dx * dx + dy * dy
    t = 0 if n == 0 else max(0, min(1, ((pt[0] - p[0]) * dx + (pt[1] - p[1]) * dy) / n))
    return ((pt[0] - (p[0] + t * dx)) ** 2 + (pt[1] - (p[1] + t * dy)) ** 2) ** 0.5


if __name__ == "__main__":
    rng = random.Random(7)
    lines = [(rng.randrange(0x78), rng.randrange(0x3F), rng.randrange(0x78), rng.randrange(0x3F), rng.randrange(16)) for _ in range(100)]
    lines += [(rng.randrange(256), rng.randrange(256), rng.randrange(256), rng.randrange(256), rng.randrange(16)) for _ in range(300)]
    for _ in range(200):                        # laser fire as drawEnemyLaser sets it up
        q, r = rng.randrange(4), rng.randrange(256)
        lines.append((255 - r, r, rng.randrange(0x78), rng.randrange(0x3F), ((~q) & 3) | (q << 2)))
    worst, mismatch = 0.0, 0
    for ln in lines:
        p, q = signed(*ln)
        got, want = clip(p, q), ideal(p, q)
        mismatch += (got is None) != (want is None)
        if got:
            worst = max(worst, *(distance(e, p, q) for e in got))
    print(f"{len(lines)} lines: worst end {worst:.2f} px from the ideal line, {mismatch} accept/reject differences")
    print("ALL OK" if worst <= 1.5 and mismatch == 0 else "FAIL")
