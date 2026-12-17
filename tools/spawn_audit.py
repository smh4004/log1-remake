"""Checks that everyone the game places stands where the player can walk up to them: python3 tools/spawn_audit.py [--all]

For every area of the converted data (out/converted/log1data): LoG1's own people and enemies at their spots, and every spot the remake
adds (side quests, the films' villains and soldiers, Namek, the party, Yardrat) where the build puts it (log1_areas.spot). A spot is
bad when it isn't a standing place the player can reach on foot (log1_areas.reachable). Prints the bad ones (--all: every
spot) and exits 1 if any of the remake's own spots is bad. LoG1's own spots are reported; the build moves the unreachable ones.
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'vendor', 'gero-tools', 'tools')]
import numpy as np  # noqa: E402
import map_convert as C, log1_areas as A  # noqa: E402
import log1_side as Z, log1_movies as M, log1_namek as N, log1_party as P, log1_yardrat as Y  # noqa: E402
L = os.path.join(ROOT, 'out', 'converted', 'log1data'); AREAS = {}


def area(n): return AREAS.setdefault(n, C.Area(L, n)) if n not in AREAS else AREAS[n]


def near_reach(a, x, y, r=24):
    R = A.reach(a); j0, j1, i0, i1 = max(0, (y - r) // 4), (y + r) // 4 + 1, max(0, (x - r) // 4), (x + r) // 4 + 1
    return bool(R[j0:j1, i0:i1].any())


def ours():
    """(area, what, at) for every spot the remake adds."""
    out = []
    for d in (Z.BUTLER, Z.COACH, Z.ELDER, Z.ANNOUNCER): out.append((d['area'], 'npc ' + d['sprite'], d['at']))
    out += [(Z.COACH['area'], 'coach foe', at) for at in Z.COACH['foes']]
    out += [(e['area'], 'elite ' + e['sprite'], e['at']) for e in Z.ELITES]
    out += [(Z.ANNOUNCER['area'], 'rematch ' + m['name'], m['at']) for m in Z.REMATCHES]
    out += [(b['area'], 'bounty ' + b['name'], b['at']) for b in Z.BOUNTIES]
    out += [(Z.BUTLER['area'], 'slipper', at) for at, _ in Z.SLIPPERS]
    out += [(Z.HELL, 'spirit ' + s['sprite'], s['at']) for s in Z.SPIRITS] + [(Z.HELL, 'steve', Z.STEVE['at'])]
    for f in M.FILMS:
        for ph in f['phases']:
            for at, s in zip(M.spots(f, ph), ph['foes']): out.append((f['area'], '%s: %s' % (f['key'], s['name']), at))
    out.append((N.VILLAGE, 'moori', N.MOORI['at'])) ; out += [(N.VILLAGE, 'home', at) for at in N.HOME]
    out += [(v['area'], 'villager ' + v['sprite'], v['at']) for v in N.VILLAGERS]
    out += [(N.HIGHLANDS, 'kid ' + k['name'], k['at']) for k in N.KIDS] + [(N.HIGHLANDS, 'straggler', at) for sq in N.SQUADS for at in sq]
    out += [(P.LOOKOUT, 'piccolo', P.PICCOLO_NPC['at']), (P.CAPSULE, 'vegeta', P.VEGETA_NPC['at'])]
    out += [(Y.AREA, 'yardrat elder', Y.ELDER['at'])] + [(Y.AREA, 'apprentice', s[k]) for s in Y.STUDENTS for k in ('a', 'b')]
    return out


if __name__ == '__main__':
    every = '--all' in sys.argv; bad_ours = still = 0
    for n, what, (x, y) in ours():
        a = area(n); old = None
        for d in range(0, 200, 4):                                          # where the build used to put it: the nearest fitting place
            old = next(((x + ox, y + oy) for ox in range(-d, d + 1, 4) for oy in range(-d, d + 1, 4) if max(abs(ox), abs(oy)) == d and A.fits(a, x + ox, y + oy)), None)
            if old: break
        new = A.spot(a, x, y); ok = old and A.reachable(a, *old)
        if not ok: bad_ours += 1
        if not A.reachable(a, *new): still += 1
        if every or not ok: print('%-3d %-28s at %-12s was %-12s %-15s now %s' % (n, what, (x, y), old, 'ok' if ok else 'UNREACHABLE', new))
    lo = 0
    for f in sorted(os.listdir(os.path.join(L, 'assets', 'maps'))):
        if not (f.startswith('area') and f.endswith('.tmx')): continue
        n = int(f[4:6])
        if not os.path.exists(os.path.join(L, 'assets', 'areas', 'area%02d.json' % n)): continue
        a = area(n)
        for s in a.info.get('actors', []):
            if s['x'] <= 0 and s['y'] <= 0: continue
            ok = A.reachable(a, s['x'], s['y'])
            if not ok: lo += 1
            if not ok and s['kind'] == 2 and not A.reachable(a, *A.spot(a, s['x'], s['y'])): still += 1
            if every or not ok: print('%-3d LoG1 %-5s %-17s at %-12s %s' % (n, 'enemy' if s['kind'] == 2 else 'npc', s['sprite'], (s['x'], s['y']), 'ok' if ok else 'UNREACHABLE -> %s' % (A.spot(a, s['x'], s['y']),)))
    print('unreachable with the old rule: %d of the remake\'s, %d of LoG1\'s | still unreachable now: %d' % (bad_ours, lo, still))
    sys.exit(1 if still else 0)
