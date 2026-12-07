"""New maps for the post-game areas, laid out fresh and built from LoG1's own tiles: Planet Vegeta (70), Elder Moori's Village (71),
the Namek Highlands (72) and Moori's two houses (73, 74).

The owner (Dec 7), of the first versions (LoG1 maps in new colours): "I said make new maps in the art style not just recolor existing ones".
So each outdoor map here has a layout of its own. Its ground, cliffs and coasts are synthesised from LoG1's maps: a design paints where the
high ground, the sea and the sand go, and every 8x8 cell then takes the source cell (all three layers) whose surroundings match the design
best and that continues its already-placed neighbours, so cliffs, rims, diagonals and shadows come out as LoG1 draws them, in shapes LoG1
never had. Objects (houses, pods, trees, rocks, the mound, pillars) are stamped whole from LoG1's maps, with their baked shadows. Nothing
here holds art: src/maps/<name>.json lists, per cell, which LoG1 cell it copies; the build reads the tiles from the converted LoG1 data.

    python3 tools/log1_newmaps.py design [name ...]   re-synthesise (needs the converted LoG1 data); writes src/maps/<name>.json and previews
    python3 tools/log1_newmaps.py preview [name ...]  previews only, from src/maps/<name>.json, into out/newmaps/
    add_area(L, name, area)                           at build time: writes area <area>.tmx, its tiles and walk layers into the converted data
    SPOTS[name]                                       named places (pixels) the areas' people, enemies and doors use
"""
import base64, colorsys, json, os, re, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'vendor', 'gero-tools', 'tools')]
MAPS = os.path.join(ROOT, 'src', 'maps')
LAYERS = ('bg3 (bottom)', 'bg2', 'bg1 (top)')


# ---------------------------------------------------------------- sources
class Bank:
    """Unique 8x8 RGBA tiles; id 0 is the empty tile."""
    def __init__(self):
        self.tiles = [np.zeros((8, 8, 4), np.uint8)]; self.ids = {self.tiles[0].tobytes(): 0}

    def add(self, t):
        if t[:, :, 3].max() == 0: return 0
        k = t.tobytes(); i = self.ids.get(k)
        if i is None: i = self.ids[k] = len(self.tiles); self.tiles.append(t.copy())
        return i


def pixel_classes(rgb):
    """1 ground blue, 2 green, 3 dark shadow, 4 sand, 5 cliff brown, 6 outline blue, 7 anything else."""
    f = rgb.astype(np.float32) / 255; r, g, b = f[..., 0], f[..., 1], f[..., 2]
    mx = f.max(-1); mn = f.min(-1); v = mx; s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0); d = mx - mn + 1e-6
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    c = np.full(rgb.shape[:2], 7, np.uint8)
    blue = (h >= 185) & (h <= 225) & (s > 0.3); bright = (v >= 0.95) & (s >= 0.45)
    c[blue & bright] = 1; c[blue & ~bright] = 6
    c[(h >= 70) & (h <= 140) & (s > 0.3)] = 2
    c[(v < 0.3) & (h >= 180) & (h <= 240)] = 3
    c[(h >= 20) & (h <= 50) & (s > 0.25) & (v > 0.75)] = 4
    c[((h < 20) | (h > 340)) & (s > 0.15) & (v > 0.35) & (v < 0.85)] = 5
    return c


class Source:
    """One converted LoG1 area: per cell its three layers' tiles (bank ids), walk flags and flattened picture."""
    def __init__(self, L, n, bank):
        import map_convert as MC
        a = MC.Area(L, n); self.n, self.W, self.H = n, a.W, a.H
        self.st = np.zeros((a.H, a.W, 3), np.int32); rgba = []
        for k, name in enumerate(LAYERS):
            g = a.L[name]; c = np.zeros((a.H * 8, a.W * 8, 4), np.uint8)
            for y in range(a.H):
                for x in range(a.W):
                    if g[y, x]:
                        t, p = a.tile(g[y, x], x, y); m = t > 0; blk = c[y * 8:y * 8 + 8, x * 8:x * 8 + 8]
                        blk[m, :3] = p[t][m]; blk[m, 3] = 255
                    self.st[y, x, k] = bank.add(c[y * 8:y * 8 + 8, x * 8:x * 8 + 8])
            rgba.append(c)
        self.flags = np.stack([(a.L[k] > 0) for k in ('walkable', 'flyable', 'shots')], -1)
        self.rgb = np.zeros((a.H * 8, a.W * 8, 3), np.uint8); self.under = np.zeros_like(self.rgb)
        for k, c in enumerate(rgba):
            m = c[:, :, 3] > 0; self.rgb[m] = c[m, :3]
            if k < 2: self.under[m] = c[m, :3]
        self.cover = rgba[1][:, :, 3] > 0
        self.pcls = pixel_classes(self.rgb); self.ucls = pixel_classes(self.under)
        self.cls = self.cell_classes()

    def cell_classes(self):
        """0 ground, 1 green, 2 sand, 3 cliff face, 4 outline or other cliff structure, 5 small decoration."""
        import scipy.ndimage as ni
        H, W = self.H, self.W
        k = self.ucls.reshape(H, 8, W, 8).transpose(0, 2, 1, 3).reshape(H, W, 64)
        cv = self.cover.reshape(H, 8, W, 8).transpose(0, 2, 1, 3).reshape(H, W, 64)
        brown = (k == 5).sum(-1); other = (cv & (k != 5)).sum(-1)
        g1 = ((k == 1) & ~cv).sum(-1); g2 = ((k == 2) & ~cv).sum(-1); g4 = ((k == 4) & ~cv).sum(-1)
        c = np.where(g2 > g1 + g4, 1, np.where(g4 > 32, 2, 0))
        c = np.where(other + brown >= 4, 4, c); c = np.where(brown >= 16, 3, c)
        st = np.isin(c, (3, 4)); lab, n = ni.label(st, np.ones((3, 3)))
        for i, sl in enumerate(ni.find_objects(lab), 1):
            h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
            if h <= 8 and w <= 6 and (lab[sl] == i).sum() <= 30: c[sl][lab[sl] == i] = 5
        return c

    def cell_img(self, y, x):
        return self.rgb[y * 8:y * 8 + 8, x * 8:x * 8 + 8]


# ---------------------------------------------------------------- synthesis (design time only)
DY0, DY1, DX0, DX1 = -6, 2, -3, 3
OFFS = [(dy, dx) for dy in range(DY0, DY1 + 1) for dx in range(DX0, DX1 + 1)]
WT = np.array([1.0 / (1 + 0.35 * max(abs(dy), abs(dx))) for dy, dx in OFFS], np.float32); WT[OFFS.index((0, 0))] = 4.0
MIS = np.ones((10, 10), np.float32); np.fill_diagonal(MIS, 0)
MIS[3, 4] = MIS[4, 3] = 0.6; MIS[5, 0] = MIS[0, 5] = 0.8; MIS[2, 0] = MIS[0, 2] = 0.5; MIS[9, :] = MIS[:, 9] = 0.6; MIS[9, 9] = 0


def windows(cls):
    H, W = cls.shape; P = np.full((H - DY0 + DY1, W - DX0 + DX1), 9, np.int32); P[-DY0:-DY0 + H, -DX0:-DX0 + W] = cls
    return np.stack([P[-DY0 + dy:-DY0 + dy + H, -DX0 + dx:-DX0 + dx + W] for dy, dx in OFFS], -1)


class Pool:
    """Every cell of the terrain sources, with its label window; cells that hold pieces of objects are never copied."""
    def __init__(self, sources):
        self.src = sources; S, F, IMG, WIN, POS, ok = [], [], [], [], [], []
        for si, s in enumerate(sources):
            w = windows(s.cls)
            POS += [(si, y, x) for y in range(s.H) for x in range(s.W)]
            S.append(s.st.reshape(-1, 3)); WIN.append(w.reshape(-1, len(OFFS)))
            IMG.append(s.rgb.reshape(s.H, 8, s.W, 8, 3).transpose(0, 2, 1, 3, 4).reshape(-1, 8, 8, 3))
            obj = ((s.ucls == 7) & s.cover).reshape(s.H, 8, s.W, 8).sum((1, 3))
            dark = (s.ucls == 3).reshape(s.H, 8, s.W, 8).sum((1, 3)) >= 4
            face = np.isin(s.cls, (3, 4)); near = np.zeros_like(face)
            for k in range(1, 5):
                sh = np.zeros_like(face); sh[k:] = face[:-k]; near |= sh
            near |= np.roll(near, 1, 1) | np.roll(near, -1, 1)
            ok.append(((s.st[:, :, 2] == 0) & (s.cls != 5) & (obj < 6) & ~(dark & ~near)).ravel())
        self.S = np.concatenate(S); self.WIN = np.concatenate(WIN).astype(np.int8)
        self.IMG = np.concatenate(IMG).astype(np.int16); self.POS = np.array(POS, np.int32); self.allowed = np.concatenate(ok)
        self.base = np.cumsum([0] + [s.H * s.W for s in sources]); self.dims = [(s.H, s.W) for s in sources]
        self.exact = {}
        for i, wv in enumerate(self.WIN): self.exact.setdefault(wv.tobytes(), []).append(i)

    def index(self, si, y, x):
        h, w = self.dims[si]
        return self.base[si] + y * w + x if 0 <= y < h and 0 <= x < w else -1


def synth(pool, target, fixed, seed=1, passes=2, wl=1.0, wa=2.5, coh=0.15, sample=400):
    """target: (H, W) classes (-1 = no preference). fixed: {(y, x): (stack, img)}. Returns the pool index per cell (-1 where fixed)."""
    rng = np.random.default_rng(seed); H, W = target.shape; tw = windows(target).astype(np.int8)
    out = np.full((H, W), -1, np.int64); stk = np.zeros((H, W, 3), np.int32); img = np.zeros((H, W, 8, 8, 3), np.int16)
    placed = np.zeros((H, W), bool)
    for (y, x), (s_, im) in fixed.items(): stk[y, x] = s_; img[y, x] = im; placed[y, x] = True
    fixedm = placed.copy(); cache = {}

    def best_global(y, x):
        t = tw[y, x]; k = t.tobytes()
        if k in cache: return cache[k]
        ex = pool.exact.get(k) if (t >= 0).all() else None
        if ex:
            ex = np.array(ex); ex = ex[pool.allowed[ex]]
        if ex is not None and len(ex): res = ex
        else:
            m = t >= 0; cost = (MIS[pool.WIN[:, m], t[m]] * WT[m]).sum(1); cost[~pool.allowed] = 1e9; res = np.argsort(cost)[:64]
        cache[k] = res; return res

    def choose(y, x, nbrs):
        coherent = []
        for dy, dx in nbrs:
            ny, nx = y + dy, x + dx
            if 0 <= ny < H and 0 <= nx < W and out[ny, nx] >= 0:
                si, sy, sx = pool.POS[out[ny, nx]]; c = pool.index(si, sy - dy, sx - dx)
                if c >= 0 and pool.allowed[c]: coherent.append(c)
        g = best_global(y, x)
        if len(g) > sample: g = rng.choice(g, sample, replace=False)
        cands = np.unique(np.concatenate([np.array(coherent, np.int64), np.asarray(g, np.int64)]))
        t = tw[y, x]; m = t >= 0; lc = (MIS[pool.WIN[cands][:, m], t[m]] * WT[m]).sum(1)
        ac = np.zeros(len(cands), np.float32)
        for dy, dx in nbrs:
            ny, nx = y + dy, x + dx
            if not (0 <= ny < H and 0 <= nx < W) or not placed[ny, nx]: continue
            P = pool.POS[cands]; sn = np.array([pool.index(si, sy + dy, sx + dx) for si, sy, sx in P]); ok = sn >= 0
            d = np.ones(len(cands), np.float32)
            if ok.any():
                same = (pool.S[sn[ok]] == stk[ny, nx]).all(1)
                diff = np.abs(pool.IMG[sn[ok]] - img[ny, nx]).mean((1, 2, 3)) / 64.0
                d[ok] = np.where(same, 0, np.minimum(diff, 1.0) * 0.5 + 0.25)
            ac += d
        cost = wl * lc + wa * ac - coh * np.isin(cands, coherent) + rng.random(len(cands)) * 0.02
        return cands[int(np.argmin(cost))]

    def put(y, x, c):
        out[y, x] = c; stk[y, x] = pool.S[c]; img[y, x] = pool.IMG[c]; placed[y, x] = True

    for p in range(passes):
        nbrs = [(-1, -1), (-1, 0), (-1, 1), (0, -1)] if p == 0 else [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]
        for y in range(H):
            for x in range(W):
                if not fixedm[y, x]: put(y, x, choose(y, x, nbrs))
    return out


# ---------------------------------------------------------------- design helpers
def poly(H, W, pts):
    from PIL import Image, ImageDraw
    im = Image.new('L', (W, H)); ImageDraw.Draw(im).polygon([(x, y) for x, y in pts], fill=1)
    return np.array(im, bool)


def blob(H, W, cy, cx, ry, rx, seed, rough=0.25):
    rng = np.random.default_rng(seed); yy, xx = np.mgrid[:H, :W]; ang = np.arctan2(yy - cy, xx - cx)
    r = 1 + rough * sum(rng.uniform(-1, 1) * np.cos(k * ang + rng.uniform(0, 6.3)) / k for k in (2, 3, 5))
    return ((yy - cy) / ry) ** 2 + ((xx - cx) / rx) ** 2 <= r ** 2


def render(lv, mat, faceh, rim=None):
    """Levels -> classes as LoG1 draws them: higher ground has an outline along its edge and a cliff face hanging below its south side."""
    H, W = lv.shape; cls = mat.copy(); P = np.pad(lv, 1, mode='edge'); low = np.zeros((H, W), bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            low |= P[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] < lv
    cls[low if rim is None else (low & rim)] = 4
    for y in range(H - 1):
        for x in range(W):
            if lv[y, x] > lv[y + 1, x]:
                for k in range(1, faceh[y, x] + 1):
                    if y + k < H and lv[y + k, x] < lv[y, x]: cls[y + k, x] = 3
    return cls


class Design:
    """A map being designed: levels, materials, face heights, objects and spots."""
    def __init__(self, name, W, H, terrain, extra=(), play=(0,), ground=(0, 2)):
        self.name, self.W, self.H, self.terrain, self.areas = name, W, H, list(terrain), list(terrain) + [a for a in extra if a not in terrain]
        self.lv = np.zeros((H, W), np.int32); self.mat = np.zeros((H, W), np.int32); self.fh = np.full((H, W), 5, np.int32)
        self.objects = []; self.spots = {}; self.play, self.ground = play, ground; self.rc = {}

    def P(self, pts): return poly(self.H, self.W, pts)

    def put(self, area, rect, at, skip=None, solid=False, thr=8, recolour=0, overlay=False, body=(3, 4, 5, 7), lthr=4, base=(3, 4, 5, 7), clean=False):
        """Stamp LoG1 area `area`'s object in rect (cells) with its corner at `at`. overlay: only its upper layers (buildings standing on
        paving); body: the pixel classes that are the object's own; lthr: how many of them an upper-layer tile needs to be part of it
        (houses: 24, so the bits of coast drawn round them stay behind); base: the classes that make a bottom-layer tile the object's
        (houses: their shadow only); clean: upper-layer tiles with coast blue in them aren't the object's (trees)."""
        self.objects.append(dict(area=area, rect=rect, at=at, skip=skip, solid=solid, thr=thr, rc=recolour, overlay=overlay, body=body, lthr=lthr,
                                 base=base, clean=clean))


def object_cells(s, rect, thr=8, skip=None):
    """Cells of an object in source s: within rect, anything on the top layer or with enough pixels that aren't ground or outline blue."""
    x0, y0, x1, y1 = rect; out = []
    for y in range(y0, y1):
        for x in range(x0, x1):
            k = s.pcls[y * 8:y * 8 + 8, x * 8:x * 8 + 8]
            if s.st[y, x, 2] or (~np.isin(k, (1, 2, 6))).sum() >= thr:
                if skip and skip(x - x0, y - y0, s, y, x): continue
                out.append((y - y0, x - x0, y, x))
    return out


def tile_object_pixels(bank, i, body=(3, 4, 5, 7)):
    """Pixels of a tile that belong to an object."""
    t = bank.tiles[i]; m = t[:, :, 3] > 0
    if not m.any(): return 0
    return int((np.isin(pixel_classes(t[:, :, :3]), body) & m).sum())


def tile_blue_pixels(bank, i):
    t = bank.tiles[i]; m = t[:, :, 3] > 0
    return int((np.isin(pixel_classes(t[:, :, :3]), (1, 6)) & m).sum()) if m.any() else 0


def part_of(bank, i, o):
    """Is an upper-layer tile part of the object (and not the coast or cliff drawn beside it)?"""
    n = tile_object_pixels(bank, i, o['body']); b = tile_blue_pixels(bank, i)
    if o['lthr'] <= 4: return n >= 4 and (b < 8 or not o['clean'])
    return n >= o['lthr'] or (n >= 12 and b == 0) or (n >= 4 and b < 8 and tile_object_pixels(bank, i, (7,)) >= 2)


def solve(d, L, seed=1):
    """Synthesise a design: returns per-cell, per-layer refs (area, y, x, recolour), flags and the class map.
    An object's cell is fixed (kept out of synthesis) when its bottom layer holds part of it (a shadow, sand, its body); otherwise the
    terrain under it is synthesised and its upper layers laid over."""
    bank = Bank(); src = {n: Source(L, n, bank) for n in d.areas}
    H, W = d.H, d.W; tgt = render(d.lv, d.mat, d.fh)
    refs = np.full((H, W, 3, 4), -1, np.int32); fixed = {}; over = {}; flags = np.zeros((H, W, 3), bool)
    walk = np.isin(d.lv, d.play) & np.isin(tgt, d.ground); flags[:, :, 0] = walk; flags[:, :, 1] = True; flags[:, :, 2] = walk
    for o in d.objects:
        s = src[o['area']]; ax, ay = o['at']; x0, y0, x1, y1 = o['rect']
        cells = ([(y - y0, x - x0, y, x) for y in range(y0, y1) for x in range(x0, x1) if s.st[y, x, 1] or s.st[y, x, 2]] if o['overlay']
                 else object_cells(s, o['rect'], o['thr'], o['skip']))
        for dy, dx, y, x in cells:
            ty, tx = ay + dy, ax + dx
            if not (0 <= ty < H and 0 <= tx < W): continue
            ref = (o['area'], y, x, o['rc'])
            if not o['overlay'] and tile_object_pixels(bank, s.st[y, x, 0], o['base']) >= o['thr']:
                fixed[(ty, tx)] = (s.st[y, x].copy(), s.cell_img(y, x).astype(np.int16))
                for k in range(3): refs[ty, tx, k] = ref
                over.pop((ty, tx), None)
            else:
                lay = [k for k in (1, 2) if s.st[y, x, k] and ((k == 2 and o['lthr'] <= 4) or o['overlay'] or part_of(bank, s.st[y, x, k], o))]
                if not lay: continue
                over[(ty, tx)] = (ref, lay)
            k = s.ucls[y * 8:y * 8 + 8, x * 8:x * 8 + 8]
            body = (np.isin(k, (5, 7)).sum() >= 16) if o['solid'] else False
            w = (bool(s.flags[y, x, 0]) if s.st[y, x, 1] and not o['overlay'] else bool(walk[ty, tx]) and not (o['overlay'] and s.st[y, x, 1])) and not body
            flags[ty, tx] = (w, True, w)
            if (ty, tx) in fixed: tgt[ty, tx] = d.ground[0]
    pool = Pool([src[n] for n in d.terrain])
    out = synth(pool, tgt, fixed, seed=seed)
    for y, x in zip(*np.nonzero(out >= 0)):
        si, sy, sx = pool.POS[out[y, x]]
        for k in range(3): refs[y, x, k] = (d.terrain[si], sy, sx, d.rc.get((y, x), 0))
    for (y, x), (ref, lay) in over.items():
        if (y, x) in fixed: continue
        for k in lay: refs[y, x, k] = ref
    return refs, flags, tgt


# ---------------------------------------------------------------- the designs
SPOTS = {}
RECOLOURS = {}                                                         # name -> [fn(rgb array) per recolour index]


def highlands():
    """The Namek Highlands: a high cliff wall along the north, terraces west and east, a great rock mound in the middle (LoG1 area 40's), and
    open blue ground between, with pillars, rock spikes, trees and sand. Path in from the landing village on the west, out to Moori's village
    on the east. Terrain from LoG1 area 28 (the plateau maze); objects from 28 and 40."""
    d = Design('highlands', 120, 80, [28], extra=[40]); P = d.P
    d.lv[:6] = 3; d.fh[:6] = 6
    d.lv[P([(0, 12), (40, 12), (40, 26), (0, 26)])] = 2
    d.lv[P([(84, 12), (120, 12), (120, 32), (100, 32), (92, 24), (84, 24)])] = 2
    d.lv[70:74] = 1; d.fh[60:] = 6
    mound_skip = lambda dx, dy, s, y, x: dx >= 42 and dy >= 28 or (s.pcls[y * 8:y * 8 + 8, x * 8:x * 8 + 8] == 6).sum() >= 6 and dx >= 38
    d.put(40, (8, 15, 57, 50), (46, 18), skip=mound_skip, solid=True)
    for at in [(20, 34), (78, 50), (104, 40)]: d.put(28, (29, 51, 33, 66), at)                       # pillars
    for r, at in [((45, 55, 49, 64), (36, 44)), ((21, 58, 25, 67), (58, 56)), ((49, 65, 53, 73), (90, 56)), ((25, 50, 28, 58), (12, 46))]:
        d.put(28, r, at)                                                                              # rock spikes
    for at in [(6, 30), (28, 30), (44, 52), (70, 60), (98, 52), (112, 56), (52, 62), (16, 54)]: d.put(28, (10, 39, 13, 46), at)
    for at in [(36, 30), (64, 52), (86, 44), (24, 58), (104, 62), (8, 44)]: d.put(28, (36, 7, 39, 12), at)
    for at in [(26, 46), (96, 60)]: d.put(28, (28, 5, 35, 12), at)                                    # sand
    for r, at in [((102, 70, 105, 73), (40, 40)), ((59, 9, 61, 11), (74, 46)), ((68, 14, 70, 16), (32, 60)), ((110, 24, 112, 26), (114, 48)),
                  ((102, 70, 105, 73), (60, 66)), ((59, 9, 61, 11), (10, 60))]:
        d.put(28, r, at)                                                                              # mushrooms
    d.spots = dict(west=(0, 34 * 8, 0, 60 * 8), east=(119 * 8, 38 * 8, 120 * 8, 64 * 8))
    return d


HOUSE = (26, 9, 51, 35)                     # LoG1 area 31's Namekian house (dome and tower), its shadow included
HOUSE_DOOR = (128, 136, 152, 184)           # its door, in pixels from the rect's corner (area 31's warp at 344,208 - 368,256)
HOUSE_OUT = (112, 200)                      # where Goku stands coming out (area 31's return point 328,272)


def village():
    """Elder Moori's Village: Namek's green sea with a large island, three Namekian houses round a sandy square (Moori's at its head), a
    second island to the east joined by a neck of land, a ring of red mushrooms, trees and small islets with rock spires. The path in from
    the highlands is the island's west arm. Terrain from LoG1 area 31 (Guru's isles); houses from 31, everything else from area 30."""
    d = Design('village', 120, 80, [31], extra=[30]); H, W = d.H, d.W
    d.mat[:] = 1; d.fh[:] = 1
    land = (blob(H, W, 40, 52, 21, 34, 11, 0.12) | blob(H, W, 46, 16, 13, 15, 12, 0.15) | blob(H, W, 30, 99, 15, 17, 13, 0.15)
            | d.P([(0, 58), (22, 55), (30, 62), (26, 74), (0, 74)]) | d.P([(78, 30), (90, 26), (92, 38), (80, 42)]))
    for cy, cx, ry, rx, sd in [(9, 12, 5, 7, 21), (12, 112, 4, 5, 22), (70, 66, 5, 8, 23), (66, 104, 6, 9, 24), (74, 40, 3, 5, 25), (6, 70, 3, 4, 26)]:
        land |= blob(H, W, cy, cx, ry, rx, sd, 0.2)
    d.lv[land] = 1; d.mat[land] = 0
    d.play = (1,)
    houses = {'moori': (34, 6), 'house_b': (84, 6), 'house_c': (4, 26)}
    def coast(dx, dy, s, y, x):                                                 # the isles drawn round the house in area 31
        return (y < 16 and x < 43) or (y < 21 and x >= 50) or y >= 34
    for at in houses.values(): d.put(31, HOUSE, at, lthr=24, skip=coast, base=(3,))
    d.put(30, (82, 56, 98, 72), (42, 36))                                        # the sandy square
    d.put(30, (84, 41, 98, 54), (64, 46))                                        # ring of red mushrooms
    for at in [(28, 20), (66, 18), (30, 50), (86, 44), (104, 34), (14, 56), (58, 54), (74, 26)]: d.put(30, (17, 43, 21, 56), at, clean=True)
    for at in [(8, 5), (100, 60), (62, 64)]: d.put(30, (97, 13, 105, 20), at)       # rock spires on the islets
    px = lambda at, off: (at[0] * 8 + off[0] - HOUSE[0] * 0, at[1] * 8 + off[1])
    d.spots = dict(west=(0, 56 * 8, 0, 74 * 8),
                   doors={k: (at[0] * 8 + HOUSE_DOOR[0], at[1] * 8 + HOUSE_DOOR[1], at[0] * 8 + HOUSE_DOOR[2], at[1] * 8 + HOUSE_DOOR[3]) for k, at in houses.items()},
                   outside={k: (at[0] * 8 + HOUSE_OUT[0], at[1] * 8 + HOUSE_OUT[1]) for k, at in houses.items()},
                   square=(50 * 8, 44 * 8))
    return d


def vegeta():
    """Planet Vegeta (Bardock's vision): the Saiyans' launch field below their city. A high plateau along the north carries the city's domes
    and towers; below its cliff, a field of craters with attack pods, between rust-red mesas, rock spikes and pillars. Terrain from LoG1
    area 28, pods and craters from 24, spikes and pillars from 28, the city's buildings from West City (17), all in Vegeta's colours."""
    d = Design('vegeta', 120, 80, [28], extra=[24, 17]); P = d.P
    d.lv[:15] = 2; d.fh[:15] = 8
    d.lv[P([(0, 30), (16, 30), (24, 38), (24, 46), (0, 46)])] = 1
    d.lv[P([(98, 26), (120, 26), (120, 44), (106, 44), (98, 36)])] = 1
    d.lv[72:75] = 1; d.fh[60:] = 5
    d.rc_names = ['ground', 'city']
    DOME, PAIR, TOWER, CUP1, CUP2 = (15, 0, 27, 11), (62, 40, 84, 59), (4, 40, 13, 62), (58, 1, 67, 15), (69, 1, 76, 15)
    for r, at in [(DOME, (6, 3)), (PAIR, (26, -4)), (TOWER, (54, -8)), (CUP1, (66, 1)), (CUP2, (78, 1)), (DOME, (92, 3)), (TOWER, (108, -8))]:
        d.put(17, r, at, overlay=True, recolour=1, skip=lambda dx, dy, s, y, x: (s.pcls[y * 8:y * 8 + 8, x * 8:x * 8 + 8] == 2).sum() >= 4)
    def pod(dx, dy, s, y, x):                           # keep the pod and its crater; leave the cliffs and trees beside it in area 24
        k = s.pcls[y * 8:y * 8 + 8, x * 8:x * 8 + 8]; grey = (k == 7).sum()
        return (((k == 5).sum() >= 16 and grey < 4) or (s.st[y, x, 2] and grey < 4 and np.isin(k, (1, 6)).sum() >= 20)
                or (dy == 0 and grey < 8) or (dx <= 2 and x <= 6 and grey < 4) or (dy <= 3 and grey < 4 and (k == 4).sum() < 4))
    POD_BIG, POD_SPIKE, POD_BROKEN, POD_SUNK = (32, 46, 51, 58), (88, 32, 100, 45), (3, 48, 18, 61), (86, 61, 100, 72)
    CRATER = (46, 26, 56, 35)                                                   # (area 24's other pods stand in front of cliffs)
    for r, at in [(POD_BIG, (18, 42)), (POD_SPIKE, (52, 40)), (POD_BROKEN, (64, 58)), (POD_BIG, (4, 60)), (POD_SUNK, (82, 48)),
                  (POD_SUNK, (32, 64)), (CRATER, (72, 30)), (CRATER, (34, 30))]:
        d.put(24, r, at, skip=pod)                                                                    # attack pods in their craters
    for r, at in [((45, 55, 49, 64), (10, 32)), ((21, 58, 25, 67), (100, 52)), ((49, 65, 53, 73), (60, 26)), ((25, 50, 28, 58), (28, 26)),
                  ((45, 55, 49, 64), (112, 60)), ((21, 58, 25, 67), (28, 54))]:
        d.put(28, r, at)                                                                              # rock spikes
    for at in [(88, 22), (46, 20)]: d.put(28, (29, 51, 33, 66), at)                                    # pillars
    for at in [(46, 34), (76, 40), (94, 62), (28, 68)]: d.put(28, (36, 7, 39, 12), at)                 # rocks
    d.spots = dict(centre=(352, 470), arrive=(352, 500))
    return d


DESIGNS = {'highlands': highlands, 'village': village, 'vegeta': vegeta}


def _vegeta_ground(rgb):
    """Namek's blue ground to Vegeta's rust dust, its red-brown cliffs and crater rims to dark maroon rock, sand to pale ochre, green to
    dull olive. Greys (the pods) stay."""
    flat = rgb.reshape(-1, 3).astype(np.float32) / 255; out = []
    for r, g, b in flat:
        h, s, v = colorsys.rgb_to_hsv(r, g, b); dd = h * 360
        if s > 0.15:
            if 170 <= dd <= 250: h, s, v = 16 / 360, min(1, s * 0.9 + 0.15), v * 0.86
            elif 25 <= dd < 70 and v > 0.7: h, s, v = 24 / 360, min(1, s * 0.95), v * 0.93
            elif dd < 45 or dd > 330: h, s, v = 6 / 360, min(1, s * 1.05), v * 0.64
            elif dd < 170: h, s, v = 40 / 360, s * 0.7, v * 0.7
        out.append(colorsys.hsv_to_rgb(h, s, v))
    return (np.array(out) * 255).round().astype(np.uint8).reshape(rgb.shape)


def _vegeta_city(rgb):
    """West City's buildings as Saiyan stone: blue glass to deep red, white and grey walls to warm sandstone."""
    flat = rgb.reshape(-1, 3).astype(np.float32) / 255; out = []
    for r, g, b in flat:
        h, s, v = colorsys.rgb_to_hsv(r, g, b); dd = h * 360
        if s > 0.2 and 200 <= dd <= 260: h, s, v = 358 / 360, min(1, s * 0.9 + 0.1), v * 0.8
        elif s <= 0.2: h, s, v = 30 / 360, 0.18 + s * 0.5, v * 0.92
        elif 20 <= dd < 50: h, s = 12 / 360, min(1, s * 1.1)
        out.append(colorsys.hsv_to_rgb(h, s, v))
    return (np.array(out) * 255).round().astype(np.uint8).reshape(rgb.shape)


RECOLOURS['vegeta'] = [_vegeta_ground, _vegeta_city]


# ---------------------------------------------------------------- storage and assembly
def save(name, refs, flags, meta):
    """refs: (H, W, 3 layers, (area, y, x, recolour)), area -1 = nothing on that layer."""
    H, W = refs.shape[:2]
    blob_ = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
    areas = sorted(set(int(a) for a in np.unique(refs[..., 0]) if a >= 0)); ai = {a: i for i, a in enumerate(areas)}
    idx = np.vectorize(lambda a: ai.get(int(a), 255))(refs[..., 0]).astype(np.uint8)
    doc = dict(name=name, size=[W, H], areas=areas, area=blob_(idx), y=blob_(np.maximum(refs[..., 1], 0).astype(np.uint8)),
               x=blob_(np.maximum(refs[..., 2], 0).astype(np.uint8)), rc=blob_(np.maximum(refs[..., 3], 0).astype(np.uint8)),
               flags=blob_(np.packbits(flags.astype(np.uint8), axis=-1)), meta=meta)
    os.makedirs(MAPS, exist_ok=True)
    json.dump(doc, open(os.path.join(MAPS, name + '.json'), 'w'), indent=0)


def load(name):
    doc = json.load(open(os.path.join(MAPS, name + '.json'))); W, H = doc['size']
    un = lambda k: np.frombuffer(base64.b64decode(doc[k]), np.uint8).reshape(H, W, 3)
    areas = doc['areas']; lut = np.array(areas + [-1] * (256 - len(areas)), np.int32)
    refs = np.stack([lut[un('area')], un('y'), un('x'), un('rc')], -1).astype(np.int32)
    flags = np.unpackbits(np.frombuffer(base64.b64decode(doc['flags']), np.uint8).reshape(H, W, 1), axis=-1)[:, :, :3].astype(bool)
    return refs, flags, doc




def assemble(L, name, bank=None, src=None):
    """Per cell, per layer RGBA tiles (recoloured), from the stored refs."""
    refs, flags, doc = load(name); H, W = refs.shape[:2]; bank = bank or Bank(); src = src if src is not None else {}
    for a in doc['areas']:
        if a not in src: src[a] = Source(L, a, bank)
    fns = RECOLOURS.get(name, [None]); cache = {}
    out = np.zeros((H, W, 3, 8, 8, 4), np.uint8)
    for y in range(H):
        for x in range(W):
            for k in range(3):
                a, sy, sx, rc = refs[y, x, k]
                if a < 0: continue
                s = src[a]; t = bank.tiles[s.st[sy, sx, k]]
                f = fns[rc] if rc < len(fns) else None
                if f is not None and t[:, :, 3].any():
                    key = (s.st[sy, sx, k], rc)
                    if key not in cache:
                        t2 = t.copy(); t2[:, :, :3] = f(t[:, :, :3]); cache[key] = t2
                    t = cache[key]
                out[y, x, k] = t
    return out, flags, doc


def picture(tiles):
    H, W = tiles.shape[:2]; img = np.zeros((H * 8, W * 8, 3), np.uint8)
    for k in range(3):
        t = tiles[:, :, k]; m = t[..., 3] > 0
        pic = t[..., :3].transpose(0, 2, 1, 3, 4).reshape(H * 8, W * 8, 3); mm = m.transpose(0, 2, 1, 3).reshape(H * 8, W * 8)
        img[mm] = pic[mm]
    return img


def add_area(L, name, area, info):
    """Write area <area> (TMX, tile sheet, area file) into the converted LoG1 data: an outdoor map from src/maps/<name>.json, or a room."""
    if name in ROOMS: tiles, flags = room(L, name)
    else: tiles, flags, doc = assemble(L, name)
    return write_area(L, area, tiles, flags, info)


def write_area(L, area, tiles, flags, info):
    from PIL import Image
    H, W = tiles.shape[:2]
    uniq = {}; sheet = []; gids = np.zeros((3, H, W), np.int64)
    for k in range(3):
        for y in range(H):
            for x in range(W):
                t = tiles[y, x, k]
                if not t[:, :, 3].any(): continue
                b = t.tobytes(); i = uniq.get(b)
                if i is None: i = uniq[b] = len(sheet); sheet.append(t)
                gids[k, y, x] = i + 1
    assert len(sheet) <= 1023, (area, len(sheet))
    snap = lambda c: tuple(int(v) & 0xF8 | int(v) >> 5 for v in c)         # the GBA's 15-bit colours (the build maps them to BF's palette anyway)
    cols = sorted({snap(c) for t in sheet for c in t[t[:, :, 3] > 0][:, :3]})
    if len(cols) > 255:                                                      # still too many: merge the closest
        q = Image.new('RGB', (len(cols), 1)); q.putdata(cols); q = q.quantize(255, method=Image.Quantize.MEDIANCUT)
        qp = q.getpalette()[:765]; qi = list(q.getdata())
        remap = {c: tuple(qp[3 * k:3 * k + 3]) for c, k in zip(cols, qi)}
    else: remap = {c: c for c in cols}
    cols = sorted(set(remap.values()))
    ci = {c: cols.index(remap[c]) + 1 for c in remap}
    ci = {k: v for k, v in ci.items()}
    im = np.zeros((512, 128), np.uint8)
    for i, t in enumerate(sheet):
        p = np.zeros((8, 8), np.uint8); m = t[:, :, 3] > 0
        p[m] = [ci[snap(c)] for c in t[m][:, :3]]
        im[(i // 16) * 8:(i // 16) * 8 + 8, (i % 16) * 8:(i % 16) * 8 + 8] = p
    pim = Image.fromarray(im, 'P'); pal = [0, 0, 0] + [v for c in cols for v in c]; pim.putpalette(pal + [0] * (768 - len(pal)))
    M = os.path.join(L, 'assets', 'maps'); pim.save(os.path.join(M, 'tiles', 'area%02d.png' % area))
    csv = lambda a: '\n' + ',\n'.join(','.join(str(int(v)) for v in row) for row in a) + '\n'
    flag = lambda m: np.where(m, 1026, 0)
    layers = [(LAYERS[0], gids[0]), (LAYERS[1], gids[1]), (LAYERS[2], gids[2]), ('walkable', flag(flags[:, :, 0])), ('flyable', flag(flags[:, :, 1])),
              ('shots', flag(flags[:, :, 2]))]
    xml = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<map version="1.10" orientation="orthogonal" renderorder="right-down" width="%d" height="%d" tilewidth="8" tileheight="8" infinite="0" '
           'nextlayerid="7" nextobjectid="1">' % (W, H),
           ' <properties><property name="area" type="int" value="%d"/><property name="screens" value="%dx%d"/></properties>' % (area, W // 30, H // 20),
           ' <tileset firstgid="1" name="area%02d" tilewidth="8" tileheight="8" tilecount="1024" columns="16">' % area,
           '  <image source="tiles/area%02d.png" width="128" height="512"/>' % area, ' </tileset>',
           ' <tileset firstgid="1024" name="flags" tilewidth="8" tileheight="8" tilecount="2" columns="2">', '  <image source="flags.png" width="16" height="8"/>',
           ' </tileset>']
    for i, (nm, a) in enumerate(layers, 1):
        xml.append(' <layer id="%d" name="%s" width="%d" height="%d"><data encoding="csv">%s</data></layer>' % (i, nm, W, H, csv(a)))
    xml.append('</map>')
    open(os.path.join(M, 'area%02d.tmx' % area), 'w').write('\n'.join(xml) + '\n')
    info = dict(info, area=area, size_tiles=[W, H], tile_anim={'first_tile': 0, 'count': 0, 'frames_mask': 1, 'speed': 5, 'b6': 2})
    info.pop('screen_tiles', None); info.pop('origin', None)
    json.dump(info, open(os.path.join(L, 'assets', 'areas', 'area%02d.json' % area), 'w'))
    return len(sheet), len(cols)


# ---------------------------------------------------------------- the houses' rooms
# LoG1's rooms are single painted pictures (areas 32, 33 and 35 are one Namekian room painted three ways), so a room can't be laid out from
# pieces like the outdoor maps. Moori's two houses are new arrangements instead: furniture cut from one room (by its own colours, or where it
# differs from the empty room) and set down in another.
def _hsv(img):
    f = img.astype(np.float32) / 255; mx = f.max(-1); mn = f.min(-1); d = mx - mn + 1e-6; r, g, b = f[..., 0], f[..., 1], f[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return h, np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0), mx


def _largest(m):
    import scipy.ndimage as ni
    lab, n = ni.label(m, np.ones((3, 3)))
    if not n: return m
    return ni.binary_fill_holes(lab == np.argmax(ni.sum(m, lab, range(1, n + 1))) + 1)


def _table(rooms):
    """Area 32's round table: where it differs from the empty room (35)."""
    d = np.sqrt(((rooms[32].astype(np.int32) - rooms[35].astype(np.int32)) ** 2).sum(2)); m = np.zeros(d.shape, bool)
    m[94:128, 52:112] = d[94:128, 52:112] > 40
    return 32, _largest(m)


def _console(rooms):
    """Area 33's white console with its green screen and blue keyboard, by its own colours."""
    h, s, v = _hsv(rooms[33]); m = ((s < 0.22) & (v > 0.55)) | ((h > 80) & (h < 170) & (s > 0.3)) | (v < 0.3) | ((h > 205) & (h < 245) & (s > 0.45) & (v < 0.85))
    box = np.zeros_like(m); box[66:122, 24:92] = True
    return 33, _largest(m & box)


ROOMS = {'house_a': (35, [(_console, (0, 0)), (_table, (70, 4))]),         # Moori's: the empty room with the console and the table
         'house_b': (33, [(_table, (74, 2))])}                              # the console room, with the table by the far wall


def room(L, name):
    bank = Bank(); base, pastes = ROOMS[name]
    src = {n: Source(L, n, bank) for n in (32, 33, 35)}; rooms = {n: s.rgb for n, s in src.items()}
    img = rooms[base].copy(); solid = np.zeros(img.shape[:2], bool)
    for fn, (dx, dy) in pastes:
        n, m = fn(rooms); ys, xs = np.nonzero(m); ok = (ys + dy >= 0) & (ys + dy < img.shape[0]) & (xs + dx >= 0) & (xs + dx < img.shape[1])
        img[ys[ok] + dy, xs[ok] + dx] = rooms[n][ys[ok], xs[ok]]
        low = ys >= ys.min() + (ys.max() - ys.min()) // 2; solid[ys[ok & low] + dy, xs[ok & low] + dx] = True
    s = src[base]; H, W = s.H, s.W
    tiles = np.zeros((H, W, 3, 8, 8, 4), np.uint8)
    for y in range(H):
        for x in range(W):
            tiles[y, x, 0, :, :, :3] = img[y * 8:y * 8 + 8, x * 8:x * 8 + 8]
            tiles[y, x, 0, :, :, 3] = np.where(img[y * 8:y * 8 + 8, x * 8:x * 8 + 8].any(-1), 255, 0)
    flags = s.flags.copy(); block = solid.reshape(H, 8, W, 8).sum((1, 3)) >= 16
    flags[block, 0] = False; flags[block, 2] = False
    return tiles, flags


def preview(L, names, out):
    from PIL import Image
    os.makedirs(out, exist_ok=True)
    for n in names:
        if n in ROOMS: tiles, flags = room(L, n)
        else: tiles, flags, doc = assemble(L, n)
        img = picture(tiles)
        Image.fromarray(img).save(os.path.join(out, n + '.png'))
        wk = np.kron(flags[:, :, 0], np.ones((8, 8), bool)); dim = img.copy(); dim[~wk] = (dim[~wk] * 0.45).astype(np.uint8)
        Image.fromarray(dim).save(os.path.join(out, n + '_walk.png'))
        print(n, img.shape)


def converted():
    return os.path.join(ROOT, 'out', 'converted', 'log1data')


if __name__ == '__main__':
    cmd = sys.argv[1]; names = sys.argv[2:] or list(DESIGNS) + list(ROOMS)
    if cmd == 'design':
        for n in [n for n in names if n in DESIGNS]:
            d = DESIGNS[n](); refs, flags, tgt = solve(d, converted())
            save(n, refs, flags, dict(spots=d.spots)); print('designed', n)
    preview(converted(), names, os.path.join(ROOT, 'out', 'newmaps'))
