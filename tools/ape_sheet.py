"""Great Ape Gohan's art: a PixelLab character's download -> src/art/great_ape_gohan.png (+ .json), the frames tools/log1_ape.py gives the game.

The art is PixelLab's: character 91ccafe0-8e98-4620-ae48-36444f83ae45, made Dec 16 2026 from a fur-only edit of a 54 px redraw of the
style candidate (the owner: "just base fur only and 64x64 is good"), with skeleton-v3 template clips breathing-idle, walking-8-frames,
cross-punch and taking-punch for south, north and west. Nothing in it comes from a ROM. Rows: down, up, side (left-facing) x idle, walk,
punch, hurt; 64x64 cells; one palette of his own 11 colours (the south view's).
Each direction is placed once for all its frames (feet on one row for every direction, so he neither hops nor bobs when he turns or moves).

usage: python3 tools/ape_sheet.py <unzipped character download> <the south rotation png (his palette)> src/art/great_ape_gohan.png
"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from skimage.color import rgb2lab

ANIMS = ('idle', 'walk', 'punch', 'hurt')
DIRS = (('south', 'down'), ('north', 'up'), ('west', 'side'))
PICK = {'idle': {'south': [2, 0], 'north': [0, 2], 'west': [1, 3]},            # Buu's Fury's slot frame counts: standing 2, walk 4, attack 4, hit 3; standing
                                                                               # starts on the breath whose head is level with the walk's
        'walk': {'south': [1, 3, 5, 7], 'north': [1, 3, 5, 7], 'west': [1, 3, 5, 7]},     # the even frames' west 0 floats 3 px above the rest
        'punch': {'south': [0, 1, 2, 3], 'north': [0, 1, 3, 4], 'west': [0, 1, 2, 5]},  # left out: frames with smears (south 4-5, north 2 and 5, west 4), west 3's tail past the cell
        'hurt': {'south': [0, 2, 4], 'north': [0, 1, 5], 'west': [0, 2, 4]}}       # north 2-4: the tail smeared
CELL = 64


def main(d, palpng, out):
    meta = json.load(open(d + '/metadata.json'))
    st = meta['states'][0] if 'states' in meta else meta
    an = st['frames']['animations']
    ref = np.array(Image.open(palpng).convert('RGBA')); pal = np.unique(ref[ref[..., 3] > 0][:, :3], axis=0)
    assert len(pal) <= 15, len(pal)
    P = rgb2lab(pal[None] / 255.)[0]
    global OUTLINE; OUTLINE = 1 + int(P[:, 0].argmin())                   # the darkest colour: his outline
    names = {a: n for n in an for a in ANIMS if a in n.lower()}
    for a in ANIMS: assert a in names, (a, list(an))
    rows, layout, log, per_dir = [], [], [], []
    for dname, bfdir in DIRS:
        frames = {}
        for a in ANIMS:
            ims = []
            for f in [an[names[a]][dname][k] for k in PICK[a][dname]]:
                im = np.array(Image.open(d + '/' + f).convert('RGBA')); al = im[..., 3] > 0
                L = rgb2lab(im[..., :3][None] / 255.)[0]; dist = ((L[:, :, None] - P[None, None]) ** 2).sum(-1)
                idx = dist.argmin(-1) + 1; far = al & (np.sqrt(dist.min(-1)) > 15)
                drop = far & (L[..., 0] > 70); idx[~al | drop] = 0        # bright colours far from his own (a hit flash) are not his
                for y, x in zip(*np.nonzero(far & ~drop)):                # a stray shade: its neighbours' colour
                    nb = [int(idx[yy, xx]) for yy in (y - 1, y, y + 1) for xx in (x - 1, x, x + 1) if (yy, xx) != (y, x)
                          and 0 <= yy < idx.shape[0] and 0 <= xx < idx.shape[1] and idx[yy, xx] and not far[yy, xx]]
                    if nb: idx[y, x] = max(set(nb), key=nb.count)
                lab, n = ndimage.label(idx > 0)
                if n > 1:
                    sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1)); keep = 1 + int(sizes.argmax())
                    for k in range(1, n + 1):
                        if k != keep and sizes[k - 1] < 12: idx[lab == k] = 0     # specks cut off from his body
                if drop.sum(): log.append('%s %s frame %d: %d far-colour pixels dropped' % (dname, a, len(ims), drop.sum()))
                ims.append(idx.astype(np.uint8))
            frames[a] = ims
        i0 = frames['idle'][0]; ys, xs = np.nonzero(i0); feet = ys.max(); cx = int(round(np.median(xs[ys >= feet - 9])))
        per_dir.append((dname, bfdir, frames, feet, cx))
    # one feet row for every direction, so he doesn't hop when he turns: as low as his standing, walking and punching frames allow
    F = min(63, min(CELL - 2 - max(np.nonzero(f)[0].max() - feet for a in ('idle', 'walk', 'punch') for f in fr[a]) for _, _, fr, feet, _ in per_dir))
    for dname, bfdir, frames, feet, cx in per_dir:
        allf = [f for a in ANIMS for f in frames[a]]
        above = feet - min(np.nonzero(f)[0].min() for f in allf)
        left = cx - min(np.nonzero(f)[1].min() for f in allf); right = max(np.nonzero(f)[1].max() for f in allf) - cx
        X = 32                                                            # his middle's column: the cell's middle (the side view is mirrored about it)
        if bfdir != 'side': X = min(max(X, 1 + left), CELL - 2 - right)    # front and back aren't mirrored: a step aside to fit is fine
        log.append('%s: feet row %d, middle column %d, reach above %d left %d right %d' % (bfdir, F, X, above, left, right))
        assert F - above >= 1 and X - left >= 1 and (X + right <= CELL - 2 or bfdir == 'side' and X + right <= CELL + 2), 'does not fit the cell: ' + log[-1]
        for a in ANIMS:
            cells = []
            for k, f in enumerate(frames[a]):
                ys, xs = np.nonzero(f); lift = max(0, ys.max() - feet + F - (CELL - 2))     # a hit frame thrown lower than the cell allows: up by that much
                if lift: log.append('%s %s frame %d: lifted %d' % (bfdir, a, PICK[a][dname][k], lift))
                c = np.zeros((CELL + 16, CELL + 16), np.uint8)
                c[ys - feet + F + 8 - lift, xs - cx + X + 8] = f[ys, xs]
                cut = c[:, CELL + 7:].copy(); c = c[8:CELL + 8, 8:CELL + 8].copy()
                if cut.any():                                            # the tail's tip past the cell's last column: cut, and the cut outlined
                    c[:, CELL - 1] = 0; edge = c[:, CELL - 2] > 0; c[edge, CELL - 2] = OUTLINE
                    log.append('%s %s frame %d: %d tail pixels past column 62 cut' % (bfdir, a, PICK[a][dname][k], int((cut > 0).sum())))
                cells.append(c)
            rows.append(cells); layout.append(dict(anim=a, dir=bfdir, frames=len(cells), source_frames=PICK[a][dname], feet=int(F), middle=int(X)))
    W = max(len(r) for r in rows)
    sheet = np.zeros((CELL * len(rows), CELL * W), np.uint8)
    for i, r in enumerate(rows):
        for j, c in enumerate(r): sheet[i * CELL:(i + 1) * CELL, j * CELL:(j + 1) * CELL] = c
    im = Image.fromarray(sheet, 'P'); flat = [0, 0, 0] + [int(v) for c in pal for v in c]; im.putpalette(flat + [0] * (768 - len(flat)))
    im.info['transparency'] = 0; im.save(out, transparency=0)
    with open(out[:-4] + '.json', 'w') as fo:
        fo.write('{"cell": %d, "colours": %d, "rows": [\n' % (CELL, len(pal)) + ',\n'.join('  ' + json.dumps(r) for r in layout) + ']}\n')
    print('\n'.join(log))


if __name__ == '__main__':
    main(*sys.argv[1:4])
