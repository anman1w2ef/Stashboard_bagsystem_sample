# Makes the models that are drawn by code (all in real size, centimeters, X width, Y up, back at z = 0, +Z the front):
#   python -I tools/make_models.py models
# - models/Pouch.obj, models/Ammo pouch.obj: the two pouches, after H3VR2's as seen in recordings.
# - models/detailed/*.obj: the seven bags as the game shows them, like the models of a PS1 game: few, large, flat faces (1.0.0-a33).
#   Six keep about to the outlines of the user's own Fusion models (models/*.obj), with pockets, lids, a few broad straps, a handle and
#   shoulder straps (Small bag 1 as in a33, the others reworked in a34); Large bag 2 is loosely after the user's reference (Escape from Tarkov's 6SH118; 1.0.0-a32).
#   The builder takes size, place and colliders from the user's models.
# Three materials: Cloth (the gray of before), Dark (lids, panels), Strap (straps).
import itertools, math, os, sys

def rounded(w, h, rt, rb, cy, n=6):
    """A rectangle with round corners (rt: top, rb: bottom), counterclockwise as seen from +Z; always 4 * (n + 1) points."""
    x, y = w / 2.0, h / 2.0
    out = []
    for cx, sy, r, a0 in ((1, 1, rt, 0), (-1, 1, rt, 90), (-1, -1, rb, 180), (1, -1, rb, 270)):
        r = max(0.02, min(r, x - 0.01, y - 0.01))
        for i in range(n + 1):
            a = math.radians(a0 + 90.0 * i / n)
            out.append((cx * (x - r) + r * math.cos(a), cy + sy * (y - r) + r * math.sin(a)))
    return out

class Model(object):
    def __init__(self):
        self.parts = []            # each: (points, faces, material); normals are smoothed inside a part only
        self.mat = "Cloth"         # what is added next

    def loft(self, rings, cap0=True, cap1=True, mat=None):
        """Closed rings of the same count, from back to front (counterclockwise as seen from the last ring's side)."""
        n, pts, faces = len(rings[0]), [p for r in rings for p in r], []
        for k in range(len(rings) - 1):
            for i in range(n):
                j = (i + 1) % n
                faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
        if cap0: faces.append(tuple(reversed(range(n))))
        if cap1: faces.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
        self.parts.append((pts, faces, mat or self.mat))

    def slab(self, w, h, rt, rb, cy, z0, z1, edge=0.3, back=0.0, cx=0.0, steps=2, n=2):
        """A rectangle with round corners from z0 to z1, its front edge (and its back edge, if back > 0) rounded; n, steps: flat faces per curve."""
        rings = []
        def ring(inset, z):
            rings.append([(cx + x, y, z) for x, y in rounded(w - 2 * inset, h - 2 * inset, rt - inset, rb - inset, cy, n=n)])
        if back > 0:
            for i in range(steps):
                a = math.radians(90.0 * i / steps)
                ring(back * (1 - math.sin(a)), z0 + back * (1 - math.cos(a)))
            ring(0, z0 + back)
        else: ring(0, z0)
        for i in range(steps + 1):
            a = math.radians(90.0 * i / steps)
            ring(edge * (1 - math.cos(a)), z1 - edge * (1 - math.sin(a)))
        self.loft(rings)

    def scaled(self, k):
        self.parts = [([(x * k, y * k, z * k) for x, y, z in pts], faces, mat) for pts, faces, mat in self.parts]
        return self

    def write(self, path, name, smooth=50.0):
        cos = math.cos(math.radians(smooth))
        v, vn, f = [], [], {"Cloth": [], "Dark": [], "Strap": []}
        for pts, faces, mat in self.parts:
            b = len(v); v += pts
            nr, at = [], {}
            for q in faces:
                n = [0.0, 0.0, 0.0]            # Newell: also right for faces that are not quite flat
                for i in range(len(q)):
                    p, r = pts[q[i]], pts[q[(i + 1) % len(q)]]
                    n[0] += (p[1] - r[1]) * (p[2] + r[2]); n[1] += (p[2] - r[2]) * (p[0] + r[0]); n[2] += (p[0] - r[0]) * (p[1] + r[1])
                l = math.sqrt(sum(c * c for c in n)) or 1.0
                nr.append((n[0] / l, n[1] / l, n[2] / l, l))
            for k, q in enumerate(faces):
                for i in q: at.setdefault(i, []).append(k)
            for k, q in enumerate(faces):
                c = []
                for i in q:
                    s = [0.0, 0.0, 0.0]
                    for m in at[i]:
                        if sum(nr[k][d] * nr[m][d] for d in range(3)) >= cos:
                            for d in range(3): s[d] += nr[m][d] * nr[m][3]
                    l = math.sqrt(sum(x * x for x in s)) or 1.0
                    vn.append((s[0] / l, s[1] / l, s[2] / l)); c.append((b + i + 1, len(vn)))
                f[mat].append(c)
        with open(path, "w", encoding="utf-8", newline="\n") as o:
            o.write("# made by tools/make_models.py (centimeters, real size)\ng %s\n" % name)
            for p in v: o.write("v %.4f %.4f %.4f\n" % p)
            for p in vn: o.write("vn %.4f %.4f %.4f\n" % p)
            for mat in ("Cloth", "Dark", "Strap"):
                if f[mat]: o.write("usemtl %s\n" % mat)
                for c in f[mat]: o.write("f " + " ".join("%d//%d" % x for x in c) + "\n")
        lo, hi = [min(p[d] for p in v) for d in range(3)], [max(p[d] for p in v) for d in range(3)]
        print("%-14s %5.1f x %5.1f x %5.1f cm, z from %.1f, %d triangles" % ((name,) + tuple(hi[d] - lo[d] for d in range(3)) + (lo[2], sum(len(c) - 2 for m in f.values() for c in m))))

def ammo_pouch():
    """H3VR2's camouflage pouch: a box with a round bottom, a flap over the top, one strap; its curves are a few flat faces (1.0.0-a34)."""
    m = Model()
    m.slab(15.0, 19.6, 2.2, 5.5, 9.8, 0.0, 7.6, edge=2.6, back=1.0)      # the body
    m.slab(15.6, 3.4, 1.6, 0.5, 18.3, 0.0, 6.0, edge=0.05, back=0.9, steps=1)  # the flap over the top
    m.slab(15.6, 8.2, 1.6, 4.0, 15.9, 5.4, 8.2, edge=2.2)                # and down the front
    m.mat = "Strap"
    m.slab(3.4, 8.0, 0.1, 0.1, 13.0, 7.2, 8.75, edge=0.1, steps=1, n=1)  # the strap
    m.slab(5.0, 3.0, 0.5, 0.5, 11.4, 7.2, 9.0, edge=0.3, steps=1, n=1)   # its buckle, a plain block
    return m

def plan(w, d, y, r):
    """A rectangle with round corners (two flat faces each) as seen from above, its back at z = 0, at the height y (counterclockwise from below)."""
    return [(x, y, z) for x, z in rounded(w, d, r, r, d / 2.0, n=2)]

def pouch():
    """H3VR2's plain big pouch: seen from above a rectangle with round corners (the user), a round bottom, a flat lid. A dump pouch: no strap or buckle (the user, 1.0.0-a39)."""
    m = Model()
    rings = []
    for a in (30.0, 60.0, 90.0):                                         # the round bottom, 9 cm high
        s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
        w, d = 21.2 * s, 14.0 * s ** 0.7
        back = (14.0 - d) * 0.4                                          # the back rounds in too, less than the front
        rings.append([(x, y, z + back) for x, y, z in plan(w, d, 9.0 * (1 - c) if a > 30 else 0.0, min(5.0, 0.4 * min(w, d)))])
    rings.append(plan(22.0, 14.4, 26.6, 5.0))
    m.loft([list(reversed(q)) for q in rings])
    def lid(w, d, y, q): return [(x, h, z + (15.0 - d) / 2.0) for x, h, z in reversed(plan(w, d, y, q))]
    m.loft([lid(23.0, 15.0, 25.2, 5.3), lid(23.0, 15.0, 27.0, 5.3), lid(20.0, 12.0, 28.4, 4.1)])
    return m.scaled(0.8)                                                 # (the user: about 80 %; 1.0.0-a35)


# ---------- the seven bags ----------

def hull(pts):
    pts = sorted(set((round(a, 4), round(b, 4)) for a, b in pts))
    def half(ps):
        h = []
        for p in ps:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 1e-9: h.pop()
            h.append(p)
        return h
    return half(pts)[:-1] + half(pts[::-1])[:-1]

def simple(line, closed=False, tol=0.12):
    """The line without the points that hardly bend it (the small fillets of the user's models)."""
    line = list(line)
    while len(line) > 3:
        worst = None
        for i in range(0 if closed else 1, len(line) if closed else len(line) - 1):
            a, p, b = line[i - 1], line[i], line[(i + 1) % len(line)]
            l = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-9
            d = abs((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / l
            if worst is None or d < worst[0]: worst = (d, i)
        if worst[0] > tol: break
        del line[worst[1]]
    return line

def hull3(pts):
    """The convex hull as polygons (point indices, counterclockwise from outside); for a few dozen points."""
    faces = {}
    for a, b, c in itertools.combinations(range(len(pts)), 3):
        u, v = [[pts[k][d] - pts[a][d] for d in range(3)] for k in (b, c)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        l = math.sqrt(sum(d * d for d in n))
        if l < 1e-6: continue
        n = [d / l for d in n]
        h = [sum(n[d] * (q[d] - pts[a][d]) for d in range(3)) for q in pts]
        if max(h) > 0.02 and min(h) < -0.02: continue
        if max(h) > 0.02: n = [-d for d in n]
        on = tuple(i for i in range(len(pts)) if abs(h[i]) <= 0.02)
        if any(set(on) <= set(k) for k in faces): continue
        for k in [k for k in faces if set(k) < set(on)]: del faces[k]
        m = [sum(pts[i][d] for i in on) / len(on) for d in range(3)]
        e = [pts[on[0]][d] - m[d] for d in range(3)]
        f = (n[1] * e[2] - n[2] * e[1], n[2] * e[0] - n[0] * e[2], n[0] * e[1] - n[1] * e[0])
        def turn(i):
            q = [pts[i][d] - m[d] for d in range(3)]
            return math.atan2(sum(q[d] * f[d] for d in range(3)), sum(q[d] * e[d] for d in range(3)))
        faces[on] = sorted(on, key=turn)
    return list(faces.values())

class Bag(Model):
    """y goes from the bottom to the top of the user's model (its middle at 0), z from the back to the front."""
    def __init__(self, name):
        Model.__init__(self)
        self.name, self.mat, self.skin = name, "Strap", []               # skin: what straps lie on: polygons, their tag

    def block(self, tag, secs, mat="Cloth"):
        """A sewn body: level sections from below: (y, half width, back z, front z, front corner cut, how far the middle bulges)."""
        rings = []
        for y, w, zb, zf, c, bulge in secs:
            k = min(1.2, w * 0.2, (zf - zb) * 0.2)
            q = [(w - k, zb), (w, zb + k), (w, zf - c), (w - c * 0.9, zf), (w * 0.38, zf + bulge)]
            rings.append([(x, y, z) for x, z in q] + [(-x, y, z) for x, z in reversed(q)])
        self.solid(rings, mat); self.keep(tag)

    def shape(self, tag, pts, mat="Cloth", pair=False, one=False):
        """An angular body: the hull of the points (x to the right; the left half is its mirror image); pair: one at each side instead; one: only as given."""
        left = [(-x, y, z) for x, y, z in pts]
        for q in ((pts,) if one else (pts, left) if pair else (sorted(set(pts + left)),)):
            self.parts.append((list(q), hull3(q), mat)); self.keep(tag)

    def grip(self, w, z, up=2.2, th=1.0, deep=2.4):
        """The carry handle on the top, of three straight pieces."""
        y = max(p[1] for q, _ in self.skin for p in q) - 0.4
        out = [(-w / 2, y), (-w / 2 + 1.0, y + up), (w / 2 - 1.0, y + up), (w / 2, y)]
        ins = [(-w / 2 + th, y), (-w / 2 + 1.0 + th * 0.8, y + up - th), (w / 2 - 1.0 - th * 0.8, y + up - th), (w / 2 - th, y)]
        self.solid([[(a[0], a[1], z - deep / 2), (a[0], a[1], z + deep / 2), (b[0], b[1], z + deep / 2), (b[0], b[1], z - deep / 2)] for a, b in zip(out, ins)])

    def back(self, x, w, top, bottom, out=2.4, th=1.0):
        """The two shoulder straps on the back: one bend each."""
        for s in (-1, 1):
            rings = []
            for y, z, k in ((top, 0.6, 1.0), (top - (top - bottom) * 0.35, -out, 1.0), (bottom, 0.6, 0.5)):
                h = w / 2.0 * k
                rings.append([(s * x - h, y, z - th / 2), (s * x + h, y, z - th / 2), (s * x + h, y, z + th / 2), (s * x - h, y, z + th / 2)])
            self.solid(rings)

    def pocket(self, tag, cx, cy, w, h, z0, z1, top=1.5, bot=1.5, edge=1.4, lean=0.0, mat="Cloth", n=1, w_top=None):
        """A pocket on the front, cut corners; lean: its front comes out that much more per centimeter downward; w_top: narrower above."""
        def ring(i, z):
            out = []
            for x, y in rounded(w - 2 * i, h - 2 * i, max(0.3, top - i * 0.5), max(0.3, bot - i * 0.5), cy, n=n):
                k = 1.0 if w_top is None else 1.0 + (w_top / float(w) - 1.0) * ((y - cy) / h + 0.5)
                out.append((cx + x * k, y, z - (y - cy) * lean if z > z0 else z))
            return out
        self.solid([ring(0, z0), ring(0, z1 - edge), ring(edge, z1)], mat); self.keep(tag)

    def keep(self, tag):
        pts, faces, _ = self.parts[-1]
        self.skin += [([pts[i] for i in q], tag) for q in faces]

    def cut(self, axis, at, on=None):
        """Where the plane x = at (axis 0) or y = at (axis 1) cuts the skin (on: only these tags): segments of (the other of x / y, z)."""
        out = []
        for q, tag in self.skin:
            if on is not None and tag not in on: continue
            pts = []
            for i in range(len(q)):
                a, b = q[i], q[(i + 1) % len(q)]
                if (a[axis] - at) * (b[axis] - at) <= 0 and a[axis] != b[axis]:
                    t = (at - a[axis]) / (b[axis] - a[axis])
                    p = [a[d] + (b[d] - a[d]) * t for d in range(3)]
                    pts.append((p[1 - axis], p[2]))
            if len(pts) >= 2: out.append((min(pts), max(pts)))
        return out

    def path(self, axis, at, w, lo=None, hi=None, zb=1.2, on=None, stop=None):
        """The line a tight strap takes: around the front from back to back, or only between lo and hi."""
        segs = self.cut(axis, at - w / 2.0, on) + self.cut(axis, at + w / 2.0, on)
        if lo is None:
            h = hull([p for s in segs for p in s])                       # counterclockwise in (u, z)
            out = []
            for i in range(len(h)):
                a, b = h[i], h[(i + 1) % len(h)]
                if a[1] >= zb: out.append(a)
                if (a[1] - zb) * (b[1] - zb) < 0:
                    t = (zb - a[1]) / (b[1] - a[1]); out.append((a[0] + (b[0] - a[0]) * t, zb))
            i = max(range(len(out)), key=lambda j: (out[j][1] == zb, out[j][0]))   # start on the back at the larger u
            out = simple(out[i:] + out[:i])
            if stop is not None:                                         # only down to there
                for i in range(1, len(out)):
                    if out[i][0] < stop:
                        a, b = out[i - 1], out[i]; t = (stop - a[0]) / (b[0] - a[0])
                        return out[:i] + [(stop, a[1] + (b[1] - a[1]) * t)]
            return out
        pts = []
        for a, b in segs:
            for u in (a[0], b[0], lo, hi):
                if lo <= u <= hi and a[0] <= u <= b[0]:
                    t = (u - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0
                    pts.append((u, a[1] + (b[1] - a[1]) * t))
        top = {}
        for u, z in pts: top[round(u, 3)] = max(z, top.get(round(u, 3), -99))
        h = hull(list(top.items()) + [(lo, -50), (hi, -50)])
        return simple(sorted((p for p in h if p[1] > -50), reverse=True))

    def ribbon(self, axis, at, w, line, t=0.45, deep=0.8, mat=None):
        """A band along the line, t out of it and deep into it."""
        n = []
        for i in range(len(line)):
            s = [0.0, 0.0]
            for a, b in ((i - 1, i), (i, i + 1)):
                if a < 0 or b >= len(line): continue
                d = (line[b][0] - line[a][0], line[b][1] - line[a][1]); l = math.hypot(*d) or 1
                s.append((d[1] / l, -d[0] / l))
            k = s[2:]
            m = (sum(c[0] for c in k), sum(c[1] for c in k)); l = math.hypot(*m); m = (m[0] / l, m[1] / l)
            c = max(0.5, m[0] * k[0][0] + m[1] * k[0][1])                # a corner's point is farther out
            n.append((m[0] / c, m[1] / c))
        rings = []
        for (u, z), (a, b) in zip(line, n):
            o, i = (u + a * t, z + b * t), (u - a * deep, z - b * deep)
            lo, hi = at - w / 2.0, at + w / 2.0
            q = ((lo, o), (hi, o), (hi, i), (lo, i))
            rings.append([(c, p[0], p[1]) if axis == 0 else (p[0], c, p[1]) for c, p in q])
        self.solid(rings, mat)

    def loop(self, y, w, tag, s):
        """A strap all around the pocket at the side s (1 right, -1 left); its ends are inside the body."""
        h = hull([p for q in self.cut(1, y - w / 2.0, (tag,)) + self.cut(1, y + w / 2.0, (tag,)) for p in q])   # counterclockwise in (x, z)
        i = min(range(len(h)), key=lambda j: (round(s * h[j][0], 2), s * h[j][1]))   # from the inner side, once around to it
        self.ribbon(1, y, w, simple(h[i:] + h[:i]))

    def solid(self, rings, mat=None):
        """loft, turned right side out whatever way the rings run."""
        self.loft(rings, mat=mat)
        pts, faces, m = self.parts[-1]
        vol = 0.0
        for q in faces:
            for i in range(1, len(q) - 1):
                a, b, c = pts[q[0]], pts[q[i]], pts[q[i + 1]]
                vol += a[0] * (b[1] * c[2] - b[2] * c[1]) + a[1] * (b[2] * c[0] - b[0] * c[2]) + a[2] * (b[0] * c[1] - b[1] * c[0])
        if vol < 0: self.parts[-1] = (pts, [tuple(reversed(q)) for q in faces], m)

    def buckle(self, axis, at, w, line, u, size=3.4, t=0.95):
        """A plastic buckle on the strap where the line passes u (on its front)."""
        best = None
        for a, b in zip(line, line[1:]):
            if min(a[0], b[0]) <= u <= max(a[0], b[0]) and a[0] != b[0]:
                z = a[1] + (b[1] - a[1]) * (u - a[0]) / (b[0] - a[0])
                if best is None or z > best[0]: best = (z, a, b)
        z, a, b = best
        l = math.hypot(b[0] - a[0], b[1] - a[1]); d = ((b[0] - a[0]) / l, (b[1] - a[1]) / l); n = (d[1], -d[0])
        if n[1] < 0: n = (-n[0], -n[1])
        for ln, wd, th in ((size, w + 1.3, t),):
            rings = []
            for s, k in ((-0.5, 1.0), (0.5, 1.0)):
                p = (u + d[0] * s * ln + n[0] * th * k, z + d[1] * s * ln + n[1] * th * k)
                q = (u + d[0] * s * ln - n[0] * 0.4, z + d[1] * s * ln - n[1] * 0.4)
                e = [(at - wd / 2, q), (at + wd / 2, q), (at + wd / 2, p), (at - wd / 2, p)]
                rings.append([(c, g[0], g[1]) if axis == 0 else (g[0], c, g[1]) for c, g in e])
            self.solid(rings)

    def vstrap(self, x, w, lo=None, hi=None, buckles=(), both=True, **k):
        for s in ((-1, 1) if both and x else (1,)):
            line = self.path(0, s * x, w, lo, hi, **k)
            self.ribbon(0, s * x, w, line)
            for u in buckles: self.buckle(0, s * x, w, line, u)

    def hstrap(self, y, w, buckles=(), t=0.45, **k):
        line = self.path(1, y, w, **k)
        self.ribbon(1, y, w, line, t)
        for u in buckles: self.buckle(1, y, w, line, u)

    def hip(self, y, h, w, side=5.0, out=2.2):
        """The hip belt: a pad behind the lower end, its wings around the sides."""
        line = [(w - 0.2, side), (w + 0.3, 0.6), (w * 0.72, -out), (-w * 0.72, -out), (-w - 0.3, 0.6), (-w + 0.2, side)]
        rings = []
        for (x, z), th in zip(line, (0.8, 1.2, 1.6, 1.6, 1.2, 0.8)):
            hh = h / 2.0 * (0.6 if th < 1 else 1.0); s = 1 if x > 0 else -1
            o = (x + (0.5 * s if abs(x) > w * 0.8 else 0), z - (th / 2 if abs(x) <= w * 0.8 else 0)); i = (x - (th * s if abs(x) > w * 0.8 else 0), z + (th / 2 if abs(x) <= w * 0.8 else 0))
            rings.append([(o[0], y - hh, o[1]), (o[0], y + hh, o[1]), (i[0], y + hh, i[1]), (i[0], y - hh, i[1])])
        self.solid(rings, "Dark")

    def handle(self, w, z, up=2.4, th=1.1, deep=2.2):
        """The carry handle on the top."""
        y = max(p[1] for q, _ in self.skin for p in q) - 0.4
        line = [(-w / 2, y - 0.6), (-w / 2 + 0.8, y + up * 0.75), (-w / 2 + 2.2, y + up), (w / 2 - 2.2, y + up), (w / 2 - 0.8, y + up * 0.75), (w / 2, y - 0.6)]
        rings = []
        for i, (a, b) in enumerate(line):
            p, q = line[max(0, i - 1)], line[min(5, i + 1)]
            l = math.hypot(q[0] - p[0], q[1] - p[1]); n = (-(q[1] - p[1]) / l, (q[0] - p[0]) / l)
            o, k = (a, b), (a - n[0] * th, b - n[1] * th)
            rings.append([(o[0], o[1], z - deep / 2), (o[0], o[1], z + deep / 2), (k[0], k[1], z + deep / 2), (k[0], k[1], z - deep / 2)])
        self.solid(rings)

    def shoulders(self, x, w, top, bottom, out=2.6, sides=(-1, 1)):
        """The two shoulder straps on the back: padded, then a thin band to the lower corner."""
        for s in sides:
            pad = [(top, 0.6), (top - 1.0, -out * 0.55), (top - (top - bottom) * 0.22, -out), (top - (top - bottom) * 0.48, -out * 0.85), (top - (top - bottom) * 0.64, -out * 0.3)]
            for line, wd, th, dx in ((pad, w, 1.3, 0.0), ([pad[-1], (bottom, 0.5)], w * 0.42, 0.5, 0.5)):
                rings = []
                for i, (y, z) in enumerate(line):
                    p, q = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
                    l = math.hypot(q[0] - p[0], q[1] - p[1]); n = ((q[1] - p[1]) / l, -(q[0] - p[0]) / l)
                    k = i / float(len(line) - 1); cx = s * (x + (w * 0.25 * k if wd == w else w * (0.25 + dx * k)))
                    h = wd / 2.0 * (0.8 if wd == w and i in (0, len(line) - 1) else 1.0)
                    a, b = (y + n[0] * th / 2, z + n[1] * th / 2), (y - n[0] * th / 2, z - n[1] * th / 2)
                    rings.append([(cx - h, a[0], a[1]), (cx + h, a[0], a[1]), (cx + h, b[0], b[1]), (cx - h, b[0], b[1])])
                self.solid(rings)

def bags():
    out = []
    def bag(name):
        out.append(Bag(name)); return out[-1]

    # Small bag 1 (21 x 33 x 16): a box, a big front pocket, its lid
    b = bag("Small bag 1")
    b.shape("body", [(9, -16.5, 0), (9, -16.5, 10.8), (10.5, -14.8, 0), (10.5, -14.8, 10.8), (10.5, 13.2, 0), (10.5, 13.2, 10.8), (7.5, 16.5, 0), (7.5, 16.5, 9)])
    b.shape("pocket", [(8, -16.2, 9), (8, -16.2, 14.6), (9.8, -14, 9), (9.8, -14, 14.6), (7.5, -13.2, 16.0), (9.8, 5, 9), (9.8, 5, 14.6), (7.5, 5, 16.0)])
    b.shape("lid", [(10.4, 0.4, 9), (10.4, 0.4, 14.9), (8.0, 0.4, 16.7), (10.4, 5.4, 9), (10.4, 5.4, 14.9), (8.0, 4.8, 16.7), (9.0, 7.0, 9), (9.0, 7.0, 14.6)], "Dark")
    b.vstrap(4.8, 2.2, on=("body",), stop=5.0); b.hstrap(-10.4, 2.2, on=("body", "pocket"))
    b.vstrap(4.8, 2.2, -5.0, 4.4, on=("pocket", "lid")); b.grip(6.0, 4.4); b.back(5.0, 3.8, 12.0, -13.0, 2.0)

    # Small bag 2 (27.6 x 41 x 15): a wedge, narrower above, a front pocket that follows it, low pockets at the sides
    b = bag("Small bag 2")
    b.shape("body", [(11.4, -20.7, 0), (11.4, -20.7, 9.8), (12.6, -18.6, 0), (12.6, -18.6, 9.0), (12.6, 6.0, 9.0), (12.6, 11.0, 0), (12.6, 11.0, 6.5), (8.4, 20.2, 0), (8.4, 20.2, 3.6),
                     (9.8, -18.6, 12.2), (9.8, 6.0, 12.2), (8.0, 15.5, 9.4)])
    b.shape("pocket", [(8.6, -18.4, 9), (8.6, -18.4, 13.6), (9.4, -15.8, 9), (9.4, -15.8, 14.2), (7.6, -15.0, 15.2), (8.4, 0.4, 9), (8.4, 0.4, 13.0), (6.8, 0.0, 14.2), (6.6, 3.6, 9), (6.6, 3.6, 11.8)])
    b.shape("side", [(11.5, -17.0, 1.5), (13.8, -17.0, 2.2), (13.8, -17.0, 7.4), (11.5, -17.0, 8.6), (11.5, -5.0, 1.5), (13.8, -6.4, 2.2), (13.8, -6.4, 7.4), (11.5, -5.0, 8.6)], "Dark", pair=True)
    b.hstrap(7.4, 2.4, on=("body",)); b.vstrap(4.4, 2.2, on=("body", "pocket"), stop=-11.0); b.grip(6.4, 2.0, deep=2.0); b.back(6.0, 4.4, 13.0, -16.0)

    # Medium bag 1 (34 x 54 x 19): narrower above, a big low pocket, a dark patch above it, a strap over each
    b = bag("Medium bag 1")
    b.shape("body", [(14.0, -27, 0), (14.0, -27, 11.5), (16.9, -23.0, 0), (16.9, -23.0, 10.5), (16.9, 6.0, 0), (16.9, 6.0, 10.5), (13.6, -23.0, 14.4), (13.6, 6.0, 14.4),
                     (11.2, 21.0, 0), (11.2, 21.0, 8.4), (9.2, 19.0, 12.0), (8.0, 27, 0), (8.0, 27, 6.0)])
    b.shape("pocket", [(11.6, -24.6, 12), (11.6, -24.6, 16.4), (13.2, -21.8, 12), (13.2, -21.8, 16.4), (10.8, -21.0, 18.7), (13.2, -7.4, 12), (13.2, -7.4, 16.4), (10.8, -8.0, 18.7), (12.0, -5.0, 12), (12.0, -5.0, 15.6)])
    b.shape("patch", [(8.4, -2.0, 13), (8.4, 7.0, 13), (8.4, -2.0, 15.2), (8.4, 7.0, 15.2)], "Dark")
    b.hstrap(11.4, 2.6, on=("body",)); b.hstrap(-14.4, 2.6, on=("body", "pocket")); b.vstrap(5.6, 2.4, on=("body",), stop=7.6); b.vstrap(5.6, 2.4, -19.0, -8.4, on=("pocket",)); b.grip(8.0, 3.0); b.back(7.2, 5.4, 18.0, -22.0)

    # Medium bag 2 (33 x 54 x 29): a big box, a tall pocket stands out of its upper front, a strap around the lower part
    b = bag("Medium bag 2")
    b.shape("body", [(14.0, -27, 0), (14.0, -27, 17.6), (16.5, -23.4, 0), (16.5, -23.4, 17.6), (13.8, -23.0, 20.8), (16.5, 18.5, 0), (16.5, 18.5, 17.6), (13.8, 18.0, 20.8), (12.4, 27, 0), (12.4, 27, 15.0), (11.6, 24.6, 18.6)])
    b.shape("up", [(11.0, -11.2, 16), (11.0, -11.2, 25.4), (13.6, -7.4, 16), (13.6, -7.4, 25.8), (11.0, -6.6, 29.2), (13.6, 14.6, 16), (13.6, 14.6, 25.8), (11.0, 14.0, 29.2), (10.4, 20.6, 16), (10.4, 20.6, 23.6)])
    b.shape("lid", [(14.2, 9.6, 16), (14.2, 9.6, 26.2), (11.4, 9.6, 30.0), (14.2, 15.2, 16), (14.2, 15.2, 26.2), (11.4, 14.4, 30.0), (11.0, 21.4, 16), (11.0, 21.4, 24.0)], "Dark")
    b.vstrap(6.2, 2.8, 2.6, 13.6, on=("up", "lid")); b.hstrap(-17.4, 2.8, on=("body",)); b.vstrap(6.2, 2.8, on=("body",), stop=19.0); b.hstrap(-3.6, 2.8, on=("body", "up")); b.grip(9.0, 7.0); b.back(7.4, 5.4, 19.0, -21.0)

    # Medium bag 3 (40 x 71 x 26): a sack with a lid over its top, a front pocket with a lid, a pocket at each side
    b = bag("Medium bag 3")
    b.shape("body", [(12.8, -31.0, 0), (12.8, -31.0, 15.4), (10.8, -30.4, 17.8), (10.0, -35.7, 0), (10.0, -35.7, 12.6), (13.6, -8.0, 0), (13.6, -8.0, 16.4), (11.4, -8.0, 19.2), (12.2, 26.0, 0), (12.2, 26.0, 14.8), (10.2, 26.0, 17.4)])
    b.shape("top", [(12.8, 21.6, -0.4), (12.8, 21.6, 15.6), (10.8, 21.6, 18.8), (13.8, 24.0, -0.4), (13.8, 24.0, 16.6), (11.6, 24.0, 20.0), (13.8, 29.4, -0.4), (13.8, 29.4, 16.0), (11.6, 29.4, 19.0), (9.0, 35.7, 1.0), (9.0, 35.7, 11.6)])
    b.shape("pocket", [(9.4, -14.4, 16), (9.4, -14.4, 23), (11.4, -11.0, 16), (11.4, -11.0, 23), (9.2, -10.6, 25.6), (11.4, 8, 16), (11.4, 8, 23), (9.2, 8, 25.6)])
    b.shape("lid", [(12.1, 3.0, 16), (12.1, 3.0, 23.4), (9.8, 3.0, 26.4), (12.1, 9.0, 16), (12.1, 9.0, 23.4), (9.8, 8.4, 26.4), (10.3, 12.4, 16), (10.3, 12.4, 22.6)], "Dark")
    for s in (-1, 1):
        b.shape("side%d" % s, [(s * x, y, z) for x, y, z in ((12, -13.6, 3), (12, 11.6, 3), (12, -13.6, 14.4), (12, 11.6, 14.4), (18.0, -13.6, 4.4), (18.0, -13.6, 12.9), (19.3, -10.8, 4.4), (19.3, -10.8, 12.9), (19.3, 7.6, 4.4), (19.3, 7.6, 12.9), (17.0, 11.6, 4.4), (17.0, 11.6, 12.9),
                     (18.0, -10.8, 2.4), (18.0, -10.8, 15.2), (18.0, 7.6, 2.4), (18.0, 7.6, 15.2))], one=True)
    b.vstrap(5.4, 2.4, on=("body", "top"), stop=10.0); b.hstrap(-24.0, 2.4, on=("body",))
    for y in (-7.4, 5.0): b.hstrap(y, 2.4, on=("body", "pocket", "lid", "side1", "side-1"))   # one tight belt around all of it, straight over the hollows between the pockets (the user, 1.0.0-a43; before, it went into them)
    b.vstrap(5.4, 2.4, -4.0, 8.2, on=("pocket", "lid")); b.grip(7.0, 6.0); b.back(6.4, 5.0, 22.0, -26.0)

    # Large bag 1 (52 x 84 x 31): a wide belly, a big dark lid over the top, a dark low pocket, two straps from one to the other
    b = bag("Large bag 1")
    b.shape("body", [(17.0, -42, 0), (17.0, -42, 18.0), (22.4, -37.0, 0), (22.4, -37.0, 19.5), (17.0, -36.0, 26.0), (26.0, -14.0, 0), (26.0, -14.0, 19.5), (18.6, -14.0, 29.4), (24.6, 6.0, 0), (24.6, 6.0, 18.5), (17.6, 6.0, 28.6),
                     (19.4, 30.0, 0), (19.4, 30.0, 16.5), (14.0, 30.0, 24.4)])
    b.shape("lid", [(20.6, 23.4, -0.6), (20.6, 23.4, 18.4), (15.0, 23.4, 27.0), (22.6, 27.0, -0.6), (22.6, 27.0, 20.0), (16.2, 27.0, 29.6), (22.6, 34.4, -0.6), (22.6, 34.4, 18.6), (16.2, 34.4, 27.6), (14.0, 42, 2.0), (14.0, 42, 15.6), (11.0, 42, 18.6)], "Dark")
    b.shape("low", [(15.0, -38.6, 20), (15.0, -38.6, 27.4), (18.6, -34.6, 20), (18.6, -34.6, 27.4), (14.6, -34.0, 31.4), (18.6, -20.0, 20), (18.6, -20.0, 28.6), (14.6, -20.6, 31.4), (16.4, -16.6, 20), (16.4, -16.6, 28.8)], "Dark")
    b.hstrap(9.0, 3.2, on=("body",)); b.hstrap(-27.0, 3.2, on=("body", "low")); b.vstrap(9.0, 3.4, on=("body", "lid", "low"), stop=-33.0); b.grip(12.0, 8.0, 2.6, 1.3, 3.0); b.back(10.0, 7.4, 24.0, -32.0, 3.0, 1.3)

    # Large bag 2 (67 x 111 x 33): a long-range pack: a puffed lid, tall side pockets, straps across everything
    b = bag("Large bag 2")
    b.block("body", [(-55.5, 17.0, 2.0, 20.0, 4.0, 0), (-51, 20.4, 0, 25.0, 5.2, 0.8), (-20, 21.6, 0, 27.4, 6.0, 1.4), (20, 20.8, 0, 26.6, 6.0, 1.4), (34, 18.4, 0, 23.4, 5.4, 0.8), (40, 17.4, 0.4, 22.0, 5.0, 0.4)])
    b.block("lid", [(33.0, 18.6, 0.4, 25.4, 5.6, 1.0), (37.0, 22.4, -0.0, 30.2, 7.4, 1.6), (46.0, 21.6, 0, 29.0, 8.0, 1.6), (52.6, 15.4, 3.4, 21.0, 6.0, 0.8), (55.5, 9.0, 6.5, 15.0, 3.4, 0)])
    for s in (-1, 1):
        b.block("side", [(-27, 5.0, 3.0, 18.0, 3.0, 0), (-23.5, 6.6, 2.0, 21.4, 3.8, 0.4), (16, 6.6, 2.0, 21.4, 3.8, 0.4), (19, 5.8, 2.6, 19.6, 3.6, 0)]); shift(b, s * 26.6, "side%d" % s)
        b.block("side", [(13.4, 7.0, 1.6, 22.4, 4.0, 0.4), (19.6, 7.0, 1.6, 22.0, 4.4, 0.4), (24.4, 4.6, 4.0, 16.0, 3.0, 0)]); shift(b, s * 26.6, "side%d" % s)
        b.block("base", [(-53.5, 1.8, 3.0, 17.0, 2.4, 0), (-50, 2.6, 2.4, 20.0, 2.8, 0), (-34.6, 2.6, 2.4, 20.0, 2.8, 0), (-33, 1.8, 3.0, 18.0, 2.4, 0)]); shift(b, s * 21.0, "base%d" % s)
    b.pocket("front", 0, -8.0, 26.0, 50.0, 22.0, 31.0, 3.0, 5.0, 2.4, 0.02)
    for y in (13.0, -4.0, -20.0):                                        # around the side pockets and the front in one, straight over the hollows between them (the user, 1.0.0-a43)
        b.hstrap(y, 2.4, buckles=(-10.6, 10.6), on=("body", "front", "side1", "side-1"))
    b.hstrap(-40.0, 2.4, buckles=(-10.0, 10.0), on=("body", "front", "base1", "base-1"))
    b.vstrap(8.4, 2.6, on=("body", "lid", "front"), buckles=(30.0, -28.0), stop=-48.0)
    b.handle(13, 9, up=2.4, th=1.4, deep=3.0); b.shoulders(10.0, 7.6, 34.0, -34.0, 3.2); b.hip(-44.0, 11.0, 20.4, 12.0, 2.8)
    return out

def shift(b, dx, tag=None, lean=None):
    """Moves the block just made sideways (and gives it another tag); lean: (from y, to y, dx more there)."""
    def m(p): return (p[0] + dx + (lean[2] * min(1.0, max(0.0, (p[1] - lean[0]) / (lean[1] - lean[0]))) if lean else 0.0), p[1], p[2])
    pts, faces, mat = b.parts[-1]
    b.parts[-1] = ([m(p) for p in pts], faces, mat)
    n = len(faces); old = b.skin[-n:]; b.skin[-n:] = [([m(p) for p in q], tag or t) for q, t in old]

if __name__ == "__main__":
    folder = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else folder                   # another folder to try things in
    ammo_pouch().write(os.path.join(out, "Ammo pouch.obj"), "Ammo pouch", smooth=1.0)
    pouch().write(os.path.join(out, "Pouch.obj"), "Pouch", smooth=1.0)
    os.makedirs(os.path.join(out, "detailed"), exist_ok=True)
    for b in bags(): b.write(os.path.join(out, "detailed", b.name + ".obj"), b.name, smooth=6.0 if b.name == "Large bag 2" else 1.0)
