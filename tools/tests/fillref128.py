"""Shared reference geometry of test_fillclip128.py and test_fillhull128.py (import with sys.path.insert(0, the tests folder): python -I does not add the script's folder).

Screen coordinates as the hull fill keeps them: x = 127 -/+ xmag (flag bit 1: left), y = 63 +/- ymag (flag bit 0: below), the vertex buffer's three bytes (xmag, ymag, flag)."""


def abs_xy(xm, ym, f):
    return 127 + (-xm if f & 2 else xm), 63 + (ym if f & 1 else -ym)


def cross(p):
    """the screen cross product of a triangle (three (x, y) points): positive is front facing (clockwise on screen)"""
    (x0, y0), (x1, y1), (x2, y2) = p
    return (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)


def span_at(p, y):
    """(left, right) of the true triangle on the line y (a float), or None"""
    xs = []
    for a in range(3):
        (xa, ya), (xb, yb) = p[a], p[(a + 1) % 3]
        if ya != yb and min(ya, yb) <= y <= max(ya, yb):
            xs.append(xa + (xb - xa) * (y - ya) / (yb - ya))
    return (min(xs), max(xs)) if xs else None
