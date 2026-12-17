"""Records the Toonami trailer's post-game clips (tools/trailer2_render.py) with the test harness, 30 frames a second: the films' villains,
Bardock on Planet Vegeta, the new Namek maps and Porunga, Yardrat and Instant Transmission, the Spirit Bomb, the party, and Shenron. The
story's clips come from tools/trailer_capture.py (the same harness, the same frame rate).

    python3 tools/trailer2_capture.py <outdir> [clip ...]

Each clip starts from a state reached the way the game's tests reach it (tools/movies_test.py's helpers, and the steps of namek_test,
yardrat_test, party_test and dragonball_test), made once and kept in <outdir>/_s. Clips land in <outdir>/<clip>/f00000.png..., each with a
'done' file. Everything is resumable, so a run cut short carries on where it stopped. Frames stay local: they come from the ROMs.
"""
import os, shutil, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.abspath(sys.argv[1]); S = os.path.join(OUT, '_s'); os.makedirs(S, exist_ok=True); WANT = sys.argv[2:]
sys.argv = [sys.argv[0], os.path.join(ROOT, 'out', 'slice', 'slice.gba'), S]
_head = open(os.path.join(ROOT, 'tools', 'movies_test.py')).read()
exec(_head[:_head.index("run(open(os.path.join(ROOT, 'tools', 'routes'")])                 # run, rd, flag, setf, place, foes, beat, go, enter, lead...
import log1_namek as N, log1_yardrat as Y, log1_party as P, log1_dragonballs as DB  # noqa: E402

FILM = {f['key']: (k, f) for k, f in enumerate(M.FILMS)}
SEL = 0x03001575                                                       # the selected move's slot (Goku's record)


def everyone():
    """(x, y) of every character object but the player (yardrat_test's npcs)."""
    b = rd(0x03001C4C, 0x80); out = []; me = player()
    for i in range(31):
        p = struct.unpack_from('<I', b, 4 + 4 * i)[0]
        if 0x02000000 <= p < 0x02040000 and p != me:
            x, y = [v >> 8 for v in struct.unpack('<2i', rd(p + 0x1A0, 8))]
            if x > 0: out.append((x, y))
    return out


def closest(at, pts): return min(pts, key=lambda p: abs(p[0] - at[0]) + abs(p[1] - at[1]))
def skills(c=0): return rec(c)['skills']
def hp_full(): return w32(0x03001574, struct.unpack('<H', rd(REC + 0x18, 2))[0] << 16)


# ---------------------------------------------------------------- states, made once
STEPS = {}


def step(name, prev):
    def deco(fn): STEPS[name] = (prev, fn); return fn
    return deco


def make(name):
    if os.path.exists(os.path.join(S, name + '.ss')): return
    prev, fn = STEPS[name]
    if prev: make(prev)
    cur[0] = prev; fn(name)
    assert os.path.exists(os.path.join(S, name + '.ss')), name
    print('state', name, flush=True)


@step('new', None)
def _new(t): run(open(os.path.join(ROOT, 'tools', 'routes', 'bf_boot_to_field.txt')).read().split('\n') + ['140'], t)


@step('post', 'new')
def _post(t):                                                          # a post-game Goku: 999 HP, strong (as movies_test)
    run(setf(M.POSTGAME) + ['w8 %08x e7' % (REC + 0x18), 'w8 %08x 03' % (REC + 0x19)] + w32(0x03001574, 999 << 16) + ['w8 %08x c8' % (REC + 0x28 + i) for i in range(3)], t)


def film_steps(key):
    k, f = FILM[key]; base = 'post'
    if f['gate']:                                                      # the film before it counts as won
        base = 'post_' + key
        step(base, 'post')(lambda t, g=FILM[f['gate']][1]: run(setf(g['paid']), t))
    step('lead_' + key, base)(lambda t: lead(f, t))

    def land(t):
        if 'lead_effects' in f: run(['20'], t)
        else: enter(f, t)
        run(place(f['centre'][0], f['centre'][1] + 50) + ['60'], t)
    step('land_' + key, 'lead_' + key)(land)
    crew = {tuple(at) for at in SPOTS[id(f['phases'][0])]}
    step('sq_' + key, 'land_' + key)(lambda t: beat(t, only=crew, until=f['phases'][0]['kills']))
    prev = 'sq_' + key
    for i, ph in enumerate(f['phases'][1:], 1):
        tag = '%s%d' % (key, i)

        def boss(t, f=f):
            text_done(t, safe=approach(f)[:2]); run(place(f['centre'][0], f['centre'][1] + 50) + ['120'], t)
        step(tag, prev)(boss)
        last = i == len(f['phases']) - 1

        def down(t, ph=ph, last=last, f=f):
            beat(t, until=ph['kills'][0]); text_done(t, safe=None if last else approach(f)[:2]); run(['60'], t)
        step('b' + tag, tag)(down)
        prev = 'b' + tag


for _k in FILM: film_steps(_k)


# Namek: the landing village, east into the Highlands, east again into Moori's village (namek_test's walk)
def walk_into(area, rect, t):
    x0, y0, x1, y1 = rect; a = area_map(area); y = (y0 + y1) // 2
    x, key = (x1 + 20, 'LEFT') if x0 == 0 else (x0 - 24, 'RIGHT')
    for dy in range(0, 60, 4):
        for yy in (y - dy, y + dy):
            if fits(a, x, yy): run(place(x, yy, 2 if key == 'LEFT' else 3) + ['10', '40 ' + key, '200'], t); return
    raise ValueError((area, rect))


for (fa, fs, fr), (ta, ts, tr) in N.PATHS:
    N.EDGES[(fa, fs)] = N.edge(area_map(fa), fits, fs, *fr); N.EDGES[(ta, ts)] = N.edge(area_map(ta), fits, ts, *tr)


@step('nm_land', 'post')
def _nm_land(t): go(N.LANDING, t); moves(); text_done(t)


@step('nm_hl', 'nm_land')
def _nm_hl(t): walk_into(N.LANDING, N.EDGES[(N.LANDING, 'east')][0], t)


@step('nm_vil', 'nm_hl')
def _nm_vil(t): walk_into(N.HIGHLANDS, N.EDGES[(N.HIGHLANDS, 'east')][0], t); run(['60'], t)


@step('nm_pg', 'nm_vil')
def _nm_pg(t):                                                         # both of Moori's requests done (as if): his next talk calls Porunga
    run(setf(N.MET), t); run(setf(N.Q1_OPEN), t); run(setf(N.Q1_PAID), t); run(setf(N.Q2_PAID), t)
    mx, my = closest(N.MOORI['at'], npcs()); run(place(mx, my + 18, 1) + ['10'], t)


# Yardrat (yardrat_test's steps): the landing, the Elder's test, Instant Transmission, King Kai's Spirit Bomb
def talk_y(x, y, t): run(place(x, y + 18) + ['4', '2 A', '40'] + ['2 A', '25'] * 25 + ['60'], t)


@step('yr_land', 'post')
def _yr_land(t): run(w32(0x0300617C, LISTS['dbgscene_yardrat_map']) + ['200', '60 B', '300'], t)


@step('yr_taught', 'yr_land')
def _yr_taught(t):
    elder = closest(Y.ELDER['at'], everyone()); talk_y(*elder, t)
    for k in range(3):
        s = closest(Y.STUDENTS[k]['a'], [p for p in everyone() if p != elder]); talk_y(*s, t); run(['30'], t)
    for k in range(3):
        s = closest(Y.STUDENTS[k]['b'], [p for p in everyone() if p != elder]); talk_y(*s, t)
    run(['30'], t); talk_y(*elder, t); run(['2 A', '30'] * 12 + ['300'], t)
    assert 14 in skills(), skills()


NAMES = [n for _, n in Y.PLACES]


def pick(place_name, t):
    run(w8(SEL, skills().index(14)) + ['4', '3 B', '20'], t)
    for _ in range(12):
        if NAMES[rd(0x03005F31, 1)[0]] == place_name: return
        run(['2 RIGHT', '10'], t)


@step('kk_there', 'yr_taught')
def _kk_there(t): run(setf(Y.VISIT + Y.KING_KAI), t); pick("King Kai's Planet", t); run(['2 A', '540'], t)


@step('kk_taught', 'kk_there')
def _kk_taught(t):
    kk = closest((248, 192), everyone()); talk_y(*kk, t); run(['2 A', '30'] * 20 + ['300'] + ['2 A', '60'] * 6 + ['300'], t)
    assert 19 in skills(), skills()


@step('sb_field', 'kk_taught')
def _sb_field(t): go(34, t); run(hp_full() + ['60'], t)                # a battlefield with enemies to throw it at


# the party (party_test's steps): Krillin at Kame House, Piccolo at the Lookout, Vegeta at Capsule Corp
def talk_p(x, y, t):
    L = place(x, y + 18) + ['4', '2 A', '40']
    for i in range(30): L += ['2 A', '25']
    run(L, t); run(w8(player() + 0x10, 0) + ['2 A', '30'] * 8 + ['200'], t)


@step('party', 'post')
def _party(t):
    run(['20'], t); talk_p(*closest((280, 240), npcs()), t)
    run(w32(0x0300617C, LISTS['15']) + ['300'], t); talk_p(*closest(P.PICCOLO_NPC['at'], npcs()), t)
    run(w32(0x0300617C, LISTS['20']) + ['300'], t); talk_p(*closest(P.VEGETA_NPC['at'], npcs()), t)
    talk_p(120, 112, t)                                                # Dr. Brief


def as_who(c, rights):
    def f(t): run(['10 L', '2 L+SELECT', '10 L', '60'] + ['4 RIGHT', '60'] * rights + ['4 A', '300'], t); go(34, t); run(['60'], t)
    return f


step('as_piccolo', 'party')(as_who(P.PICCOLO, 1)); step('as_krillin', 'party')(as_who(P.KRILLIN, 2)); step('as_vegeta', 'party')(as_who(P.VEGETA, 3))


# Shenron (dragonball_test's steps): the radar from Bulma, six balls in hand, the seventh in the Battlegrounds
@step('db_radar', 'post')
def _db_radar(t): talk_p(320, 192, t)


@step('db_six', 'db_radar')
def _db_six(t):
    by = {}
    for k in range(6): f = DB.DB_BALL + k; by[f >> 3] = by.get(f >> 3, rd(FLAGS + (f >> 3), 1)[0]) | 1 << (f & 7)
    run(['w8 %08x 01' % (0x0300106A + DB.ITEM + k) for k in range(6)] + ['w8 %08x %02x' % (FLAGS + a, v) for a, v in by.items()], t)
    run(w32(0x0300617C, LISTS[str(DB.AREAS[6])]) + ['300'] + ['2 A', '30'] * 14 + ['200'], t)


# ---------------------------------------------------------------- clips
class Clip:
    def __init__(self, name, start):
        make(start); self.name, self.n, self.tag = name, 0, '_c_' + name; self.d = os.path.join(OUT, name)
        shutil.rmtree(self.d, ignore_errors=True); os.makedirs(self.d); cur[0] = start

    def go(self, lines):                                               # unrecorded: instant writes
        if lines: run(lines, self.tag)

    def rec(self, *steps):
        L = []
        for fr, k in steps:
            for _ in range(0, fr, 2): L += ['2 ' + k if k else '2', 'shot ../%s/f%05d' % (self.name, self.n)]; self.n += 1
        run(L, self.tag)

    def done(self): open(os.path.join(self.d, 'done'), 'w').close(); print(self.name, self.n, flush=True)


def beside(ex, ey, x):
    """Where Goku stands to hit an enemy at (ex, ey): level with him on the side he's on, else the other side, else below. (x, y, facing)."""
    a = area_map(area_no())
    for sx, d in ((ex - 24, 3), (ex + 24, 2)) if x < ex else ((ex + 24, 2), (ex - 24, 3)):
        if fits(a, sx, ey): return sx, ey, d
    return ex, ey + 20, 1


def fight(c, frames, only=None, special=None, every=3, keep=True):
    """Fights the nearest enemy for about `frames`: steps beside him when he gets away, three punches and a ki blast, Goku's HP topped up
    and (keep) the enemy's kept above half, so a boss doesn't fall mid-clip. special: (character, slot) held and let go every `every` rounds."""
    done, hp0, r = 0, {}, 0
    while done < frames:
        f = [q for q in foes() if only is None or q[3] in only]
        if not f: c.rec((20, '')); done += 20; continue
        x, y = pos(); p, ex, ey, _ = min(f, key=lambda q: abs(q[1] - x) + abs(q[2] - y))
        L = hp_full()
        if keep:
            hp = struct.unpack('<i', rd(p + 0x28C, 4))[0]; hp0.setdefault(p, hp)
            if hp < hp0[p] // 2: L += w32(p + 0x28C, hp0[p])
        if abs(ex - x) > 44 or abs(ey - y) > 18:
            sx, sy, d = beside(ex, ey, x); L += place(sx, sy, d); x = sx
        c.go(L); k = 'RIGHT' if ex > x else 'LEFT'; r += 1
        if special and r % every == 0:
            ch, slot = special; c.go(w8(REC + 0x68 * ch + 0x15, slot)); c.rec((2, k), (50, 'B'), (40, '')); done += 92
        else:
            c.rec((2, k), (6, 'A'), (8, ''), (6, 'A'), (8, ''), (6, 'A'), (10, ''), (6, 'B'), (16, '')); done += 68


CLIPS = {}


def clip(name):
    def deco(fn): CLIPS[name] = fn; return fn
    return deco


def film_clips(key):
    k, f = FILM[key]; crew = {tuple(at) for at in SPOTS[id(f['phases'][0])]}

    def crew_clip(n):
        c = Clip(n, 'land_' + key); fight(c, 480, only=crew, keep=False); c.done()
    CLIPS[key + '_crew'] = crew_clip
    for i, ph in enumerate(f['phases'][1:], 1):
        def boss_clip(n, tag='%s%d' % (key, i)):
            c = Clip(n, tag); c.rec((40, '')); fight(c, 600); c.done()
        CLIPS['%s%d' % (key, i)] = boss_clip


for _k in FILM: film_clips(_k)


@clip('highlands')
def _highlands(n):                                                     # flies east across the Highlands
    c = Clip(n, 'nm_hl'); c.rec((20, ''), (2, 'R'), (40, ''), (150, 'RIGHT'), (40, 'UP'), (150, 'RIGHT'), (60, 'DOWN'), (60, 'RIGHT')); c.done()


@clip('village')
def _village(n):                                                       # flies in over the sea to Moori's square
    c = Clip(n, 'nm_vil'); c.rec((20, ''), (2, 'R'), (40, ''), (140, 'RIGHT'), (90, 'UP'), (90, 'RIGHT'), (80, 'UP'), (60, '')); c.done()


@clip('porunga')
def _porunga(n):
    c = Clip(n, 'nm_pg'); c.rec((10, 'UP'), (20, ''))
    for _ in range(14): c.rec((2, 'A'), (70, ''))
    c.rec((120, '')); c.done()


@clip('yardrat')
def _yardrat(n):
    c = Clip(n, 'yr_land'); c.rec((20, ''), (2, 'R'), (40, ''), (120, 'UP'), (100, 'LEFT'), (100, 'UP')); c.done()


@clip('instant')
def _instant(n):                                                       # the picker, then the blink to King Kai's planet
    c = Clip(n, 'yr_taught'); c.go(w8(SEL, skills().index(14)) + setf(Y.VISIT + Y.KING_KAI)); c.rec((10, ''), (3, 'B'), (60, ''))
    for _ in range(12):
        if NAMES[rd(0x03005F31, 1)[0]] == "King Kai's Planet": break
        c.rec((2, 'RIGHT'), (30, ''))
    c.rec((40, ''), (2, 'A'), (400, '')); c.done()


@clip('spirit_bomb')
def _spirit_bomb(n):
    c = Clip(n, 'sb_field'); fight(c, 140, keep=False); c.go(w8(SEL, skills().index(19)) + hp_full())
    c.rec((240, 'B'), (200, '')); c.done()


@clip('vegeta')
def _vegeta(n): c = Clip(n, 'as_vegeta'); fight(c, 540, special=(P.VEGETA, 1), every=2, keep=False); c.done()


@clip('piccolo')
def _piccolo(n): c = Clip(n, 'as_piccolo'); fight(c, 420, special=(P.PICCOLO, 3), every=2, keep=False); c.done()


@clip('krillin')
def _krillin(n): c = Clip(n, 'as_krillin'); fight(c, 420, special=(P.KRILLIN, 1), every=2, keep=False); c.done()


@clip('switch')
def _switch(n):                                                        # L + SELECT: the party picker, to Vegeta
    c = Clip(n, 'party'); c.rec((20, ''), (10, 'L'), (2, 'L+SELECT'), (10, 'L'), (60, ''))
    for _ in range(3): c.rec((4, 'RIGHT'), (50, ''))
    c.rec((4, 'A'), (200, '')); c.done()


@clip('shenron')
def _shenron(n):
    SP = DB.spots(os.path.join(ROOT, 'out', 'converted', 'log1data')); x, y = SP[DB.AREAS[6]]
    for dx, dy, d, key in ((0, 30, 1, 'UP'), (0, -24, 0, 'DOWN'), (30, 0, 2, 'LEFT'), (-30, 0, 3, 'RIGHT')):
        cur[0] = 'db_six'; run(place(x + dx, y + dy, d) + ['10', '20 ' + key, '30'], '_try')
        if flag(DB.DB_BALL + 6): break
    c = Clip(n, 'db_six'); c.go(place(x + dx, y + dy, d)); c.rec((20, ''), (20, key), (30, ''))
    for _ in range(25):
        if rd(0x03005F30, 1)[0] == 1: break
        c.rec((2, 'A'), (70, ''))
    c.rec((150, '')); c.done()


if __name__ == '__main__':
    for name in WANT or list(CLIPS):
        if os.path.exists(os.path.join(OUT, name, 'done')): continue
        CLIPS[name](name)
