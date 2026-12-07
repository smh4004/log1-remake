"""Expanded Namek (post-game): Elder Moori's village and the highlands on the way there, his two requests, and Porunga's three wishes.
All text here is original; no art is stored (the new areas' maps are tools/log1_newmaps.py's, made at build time from LoG1's own tiles).

After the ending the Namekians are home. East of the landing village (area 24) a path climbs into the Namek Highlands (area 72: a new map
of terraces round a great rock mound), and past them lies Elder Moori's Village (area 71: a new map, three Namekian houses round a sandy
square on an island in Namek's green sea), with two houses to visit (73, 74: Namekian rooms with their furniture rearranged). Moori's is
the house at the head of the square; the second is on the east island; the third's owner stands in his doorway. Moori asks two things:
    Frieza's stragglers: three squads of his soldiers still hide in the highlands. Beat all six; Moori gives Goku the Saiyan Boots they left.
    The lost children: three Namekian children wandered off into the highlands. Find each and send him home; Moori's healers give Goku
        three Senzu Beans.
With both done, Moori calls Porunga with the Namekian Dragon Balls, and Porunga grants three wishes (src/flight.c's picker, as Shenron's).

    add_areas(L)                before the areas are built: writes areas 71-74 into the converted LoG1 data
    lists(st)                   talks, the doors between areas, Porunga and his wishes
    checks(st)                  lines for side_check (the last straggler down)
    install(n, a, ...)          each area's people, enemies and edge doors (as log1_side.install)
    porunga_rows(log1, bf, named)   Porunga's choices for src/flight.c's picker: {flag, list, picture}
Flags 920-939 (scene spawn flags stop below 920) and 981-989.
"""
import json, os, re, struct, sys, colorsys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'vendor', 'gero-tools', 'tools')]

NOOP, QF = 895, 420
POSTGAME = QF + 68
VILLAGE, HIGHLANDS, HOUSE_A, HOUSE_B, LANDING = 71, 72, 73, 74, 24
MAP = {VILLAGE: 'village', HIGHLANDS: 'highlands', HOUSE_A: 'house_a', HOUSE_B: 'house_b'}      # tools/log1_newmaps.py's maps
SOURCE = {VILLAGE: 31, HIGHLANDS: 40, HOUSE_A: 32, HOUSE_B: 33}      # whose area file each starts from (LoG1's village, battlefield, rooms)
MUSIC = {VILLAGE: 8, HIGHLANDS: 5, HOUSE_A: 8, HOUSE_B: 8}           # LoG1's Namek village song; the highlands get Namek's open-country song
START = {VILLAGE: (24, 528), HIGHLANDS: (40, 376), HOUSE_A: (176, 136), HOUSE_B: (176, 136)}
HOUSE_OF = {HOUSE_A: 'moori', HOUSE_B: 'house_b'}                    # which of the village's houses each room is (house_c has no room)
NAMES = {VILLAGE: "Moori's Village", HIGHLANDS: 'Namek Highlands', HOUSE_A: "Moori's Village", HOUSE_B: "Moori's Village"}

MET, Q1_OPEN, Q1_PAID, Q2_PAID, PG_DONE, HINT = 920, 921, 922, 923, 924, 925
STRAGGLER = 926                                  # six: 926-931
FOUND = 932                                      # three: 932-934
SAID_DONE = 935                                  # the last straggler's line
PG_ASK, PG_W1, PG_W2 = 981, 982, 983             # src/flight.c porunga_ask; the wishes so far
DB_DARK, DB_POWER, DB_MASTERY, DB_GEAR = 796, 780, 781, 783
SAIYAN_BOOTS, SENZU = 107, 11

MOORI = dict(sprite='guru', at=(440, 300), look='moori')                  # at the head of the sandy square, below his house
HOME = [(400, 336), (440, 336), (480, 336)]                           # where the children stand once they're home
VILLAGERS = [dict(area=VILLAGE, sprite='namekian1', at=(144, 408), talk="Oh, don't mind the mess in there! Elder Moori says you saved all of Namek. Twice! Or was it once, and very loudly?"),
             dict(area=VILLAGE, sprite='namekian2', at=(760, 330), talk="We planted new Ajissa trees the day we came home. In a hundred years this whole valley will be green again."),
             dict(area=HOUSE_A, sprite='namekian3', at=(120, 96), talk="Make yourself at home. Namekians only drink water, so I'm afraid there's nothing else to offer you."),
             dict(area=HOUSE_B, sprite='namekian4', at=(220, 96), talk="When the Dragon Balls are idle, the Elder keeps them in a stone box under the floor. Don't tell anyone I said that.")]
KIDS = [dict(at=(100, 280), look='kid1', robe=(120, 170, 255), name='Cargo', line="I was chasing a Namek frog and now I don't know where I am..."),
        dict(at=(720, 330), look='kid2', robe=(255, 150, 120), name='Pine', line="I wanted to see the place where Frieza fought. It's just rocks."),
        dict(at=(880, 540), look='kid3', robe=(150, 230, 140), name='Ruu', line="The others dared me to sleep out here. I don't like the noises.")]
SQUADS = [[(280, 400), (320, 420)], [(560, 500), (600, 520)], [(820, 380), (850, 410)]]
SOLDIERS = ['hench2', 'hench4', 'hench6']


def add_areas(L):
    """Areas 71-74 in the converted data, from tools/log1_newmaps.py's maps: the village's two open houses lead into 73 and 74, which lead back."""
    import log1_newmaps
    spots = log1_newmaps.load('village')[2]['meta']['spots']
    warp = lambda rect, to, x, y: dict(label='nm_door_%d' % to, kind='warp', rect=list(rect), mode=1, arg=0, to_area=to, to_x=x, to_y=y)
    doors = {VILLAGE: [warp(spots['doors'][HOUSE_OF[h]], h, *START[h]) for h in (HOUSE_A, HOUSE_B)]}
    for h in (HOUSE_A, HOUSE_B): doors[h] = [warp((145, 145, 215, 167), VILLAGE, *spots['outside'][HOUSE_OF[h]])]     # LoG1's rooms' way out
    for n, name in MAP.items():
        info = json.load(open(os.path.join(L, 'assets', 'areas', 'area%02d.json' % SOURCE[n])))
        info = dict(info, actors=[], pickups=[], objects=[], triggers=doors.get(n, []), start=list(START[n]), music=MUSIC[n])
        log1_newmaps.add_area(L, name, n, info)


def edge(a, fits, side, y0, y1):
    """A walk-in rectangle at the map's west or east edge, over the rows y0-y1: from the edge to just inside the farthest ground Goku can
    stand on there (positions are a 16x8 footprint's corner), at least 16 pixels deep (ground that runs right to the edge would otherwise
    leave a sliver Goku can't step into), and a spot a little further in, to arrive at coming the other way."""
    W = a.W * 8
    xs = [x for x in range(0, W, 4) for y in range(y0, y1, 4) if fits(a, x, y)]
    assert xs, (a, side, y0, y1)
    if side == 'west':
        x = min(xs); ys = [y for y in range(y0, y1, 4) if fits(a, x, y)]; y = ys[len(ys) // 2]
        return (0, y0, max(x + 4, 16), y1), (max(x, 8) + 24, y)
    x = max(xs); ys = [y for y in range(y0, y1, 4) if fits(a, x, y)]; y = ys[len(ys) // 2]
    return (min(x - 3, W - 16), y0, W, y1), (min(x, W - 24) - 24, y)


# the doors between areas: (area, side, rows) -> (area, side, rows); filled in by install() as each area is built
PATHS = [((LANDING, 'east', (200, 330)), (HIGHLANDS, 'west', (290, 460))), ((HIGHLANDS, 'east', (330, 490)), (VILLAGE, 'west', (470, 590)))]
EDGES = {}                                                          # (area, side) -> (rect, arrival)


def say(st, who, text):
    from convert_log1 import split_line
    if who == 'narrator': return ['say narrator ' + p for p in split_line(text)]
    return st.say([dict(who=who, text=text)])


def narrate(text): return say(None, 'narrator', text)


def lists(st):
    o = []; S = lambda who, t: say(st, who, t)
    G = lambda t: S('goku', t); E = lambda t: S('moori', t); P = lambda t: narrate('Porunga: ' + t)
    # the doors: each edge warps to the edge it faces (arrival spots come from install(), which runs after the lists: see door_lists)
    # the hint on landing, once
    o += ['list nm_hint', 'set_flag %d' % NOOP, 'unless_flag %d nm_hint_e' % POSTGAME, 'if_flag %d nm_hint_e' % HINT, 'set_flag %d' % HINT]
    o += narrate("A Namekian waves from a doorway: \"Elder Moori has been hoping you'd come. His village is past the highlands, east of here.\"")
    o += ['label nm_hint_e', 'stop']
    # Elder Moori
    o += ['list nm_moori', 'set_flag %d' % NOOP, 'if_flag %d nm_m1' % MET]
    o += E("Son Goku. Welcome. I am Moori, elder of this village. Every Namekian alive owes you our home.")
    o += G("Aw, it was nothing. Well, it was something. Is everybody doing okay out here?")
    o += E("Mostly. But two things trouble me. A few of Frieza's soldiers were left behind, and they hide in the highlands and raid our gardens.")
    o += E("And three of our children have wandered off into those same highlands. Cargo, Pine and Ruu. If you see them, send them home.")
    o += G("Leave it to me!") + ['set_flag %d' % MET, 'set_flag %d' % Q1_OPEN] + narrate("Elder Moori's requests: drive off Frieza's stragglers, and find the three lost children.") + ['stop']
    o += ['label nm_m1', 'if_flag %d nm_m2' % Q1_PAID] + ['unless_flag %d nm_m2' % (STRAGGLER + i) for i in range(6)]
    o += E("The soldiers are gone? Then our gardens are safe. They left these behind. Their armour never fit a Namekian anyway.")
    o += ['do call 147 %d' % SAIYAN_BOOTS, 'set_flag %d' % Q1_PAID] + narrate("Goku received the Saiyan Boots!") + ['goto nm_m4']
    o += ['label nm_m2', 'if_flag %d nm_m3' % Q2_PAID] + ['unless_flag %d nm_m3' % (FOUND + i) for i in range(3)]
    o += E("All three children are home, scolded and fed. Our healers want you to have these. Senzu Beans travel well, they tell me.")
    o += ['do call 128 %d' % SENZU] * 3 + ['set_flag %d' % Q2_PAID] + narrate("Goku received three Senzu Beans!") + ['goto nm_m4']
    o += ['label nm_m3', 'unless_flag %d nm_m5' % Q1_PAID, 'unless_flag %d nm_m5' % Q2_PAID, 'if_flag %d nm_m6' % PG_DONE, 'goto nm_pg']
    o += ['label nm_m4', 'unless_flag %d nm_m5' % Q1_PAID, 'unless_flag %d nm_m5' % Q2_PAID, 'if_flag %d nm_m6' % PG_DONE]
    o += ['label nm_pg'] + E("You have done everything I asked and more. We have gathered our Dragon Balls again. Let Porunga thank you properly.")
    o += narrate("Moori sets out seven Dragon Balls, each the size of a boulder, and calls out in the old Namekian tongue.")
    o += ['set_flag %d' % DB_DARK] + narrate("The sky goes black. A towering figure with great horns and folded arms rises over the village.")
    o += P("I AM PORUNGA. I WILL GRANT ANY THREE WISHES WITHIN MY POWER. SPEAK THE FIRST.") + G("Three?! Shenron only gives one!")
    o += ['do call 30 %d' % PG_W1, 'do call 30 %d' % PG_W2, 'set_flag %d' % PG_ASK, 'stop']
    o += ['label nm_m5']
    o += ['if_flag %d nm_m5a' % Q1_PAID] + E("Frieza's stragglers still hide in the highlands. There are six of them.") + ['label nm_m5a']
    o += ['if_flag %d nm_m5b' % Q2_PAID] + E("Cargo, Pine and Ruu are still out in the highlands. Please, find them.") + ['label nm_m5b', 'stop']
    o += ['label nm_m6'] + E("Rest here whenever you like, Goku. This village will always be glad to see you.") + ['stop']
    # Porunga's wishes: each grants, then asks for the next, or says farewell after the third
    for key, line, grant in WISH_LINES:
        lab = 'nm_w_' + key
        o += ['list ' + lab, 'set_flag %d' % NOOP] + G(line) + P("IT SHALL BE DONE.") + grant(st)
        o += ['if_flag %d %s_3' % (PG_W2, lab), 'if_flag %d %s_2' % (PG_W1, lab), 'set_flag %d' % PG_W1] + P("SPEAK YOUR SECOND WISH.") + ['set_flag %d' % PG_ASK, 'stop']
        o += ['label %s_2' % lab, 'set_flag %d' % PG_W2] + P("SPEAK YOUR LAST WISH.") + ['set_flag %d' % PG_ASK, 'stop']
        o += ['label %s_3' % lab] + P("YOUR WISHES ARE GRANTED. FAREWELL.") + ['do call 30 %d' % DB_DARK, 'set_flag %d' % PG_DONE]
        o += narrate("Porunga is gone, and the Dragon Balls turn to grey stone. In a year they'll wake again.") + ['stop']
    # villagers and the children
    for i, v in enumerate(VILLAGERS): o += ['list nm_v%d' % i, 'set_flag %d' % NOOP] + S('narrator', v['talk']) + ['stop']
    for i, k in enumerate(KIDS):
        o += ['list nm_k%d' % i, 'set_flag %d' % NOOP, 'if_flag %d nm_k%d_e' % (FOUND + i, i)] + narrate('%s: %s' % (k['name'], k['line']))
        o += G("Elder Moori's looking for you! Head straight home, okay? I'll keep the path clear.") + narrate("%s runs off toward the village." % k['name'])
        o += ['set_flag %d' % (FOUND + i), 'label nm_k%d_e' % i, 'stop']
        o += ['list nm_kh%d' % i, 'set_flag %d' % NOOP] + narrate("%s: Thanks for finding me, Goku! I'm never going out there again. Probably." % k['name']) + ['stop']
    return o


def _gear(st):
    import log1_dragonballs as D
    o = []
    for i, (g, name) in enumerate(D.GEAR):
        o += ['if_flag %d nm_g%d_%%s' % (DB_GEAR + i, i), 'set_flag %d' % (DB_GEAR + i), 'do call 147 %d' % g] + narrate("Goku received the %s!" % name) + ['goto nm_gd_%s']
        o += ['label nm_g%d_%%s' % i]
    o += ['do call 147 %d' % D.GEAR[0][0]] + narrate("Goku received another %s!" % D.GEAR[0][1]) + ['label nm_gd_%s']
    return o


WISH_LINES = [('power', "Make me stronger!", lambda st: ['set_flag %d' % DB_POWER] + narrate("Power floods in! Strength, power and endurance each rise by 5.")),
              ('senzu', "Senzu Beans, please! Lots!", lambda st: ['do call 128 %d' % SENZU] * 10 + narrate("Ten Senzu Beans fall out of the sky.")),
              ('mastery', "Make my Kaioken and Super Saiyan perfect!", lambda st: ['set_flag %d' % DB_MASTERY] + narrate("The Kaioken and Super Saiyan are both mastered: Level 3.")),
              ('gear', "Something really rare to wear!", lambda st: [l.replace('%s', 'w') for l in _gear(st)])]
WISHES = [('power', 'Make me stronger'), ('senzu', 'Senzu Beans'), ('mastery', 'Master my forms'), ('gear', 'Rare gear')]


def porunga_rows(log1, bf, named):
    import log1_yardrat
    return [(NOOP, named['nm_w_' + key], log1_yardrat.picker_art(log1, bf, name, "Porunga's wish")[0]) for key, name in WISHES]


def checks(st):
    """In side_check: the last straggler down."""
    o = ['if_flag %d nm_c1' % SAID_DONE] + ['unless_flag %d nm_c1' % (STRAGGLER + i) for i in range(6)] + ['set_flag %d' % SAID_DONE]
    o += narrate("That was the last of Frieza's stragglers. Elder Moori will want to hear about it.") + ['label nm_c1']
    return o


def kid_tint(robe):
    """A Namekian child in his own robe colour: green skin and outlines kept."""
    def f(pal):
        out = pal.copy()
        for i, (r, g, b) in enumerate(pal):
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255); d = h * 360
            if v < 0.2 or s < 0.15 or 70 <= d <= 170: continue                              # outlines, whites, green skin
            nh, ns, nv = colorsys.rgb_to_hsv(*(c / 255 for c in robe)); out[i] = [int(round(c * 255)) for c in colorsys.hsv_to_rgb(nh, ns, nv * (0.5 + 0.5 * v))]
        return out
    return f


def install(n, a, fits, r, actors, put, named, spawns, foe, walkins, BF_IDX, spot, npc_rec):
    """This area's Namek content. spot(x, y): the nearest place an actor fits; npc_rec(sprite, x, y, talk, tint, look) -> (record, actor)."""
    for (fa, fs, fr), (ta, ts, tr) in PATHS:                       # the doors along the way, both directions
        for (sa, ss, sr), (da, ds, dr) in (((fa, fs, fr), (ta, ts, tr)), ((ta, ts, tr), (fa, fs, fr))):
            if n == sa:
                rect, _ = EDGES[(sa, ss)]; walkins.append((n,) + rect + (named['nm_door_%d_%s' % (sa, ss)],))
    if n == LANDING: walkins.append((n, 0, 0, a.W * 8, a.H * 8, named['nm_hint']))
    if n == VILLAGE:
        x, y = spot(*MOORI['at']); rec, _ = npc_rec(MOORI['sprite'], x, y, named['nm_moori'], None, MOORI['look']); spawns.append((POSTGAME, n, rec, 0, 0))
        for i, k in enumerate(KIDS):                                 # home, once found
            x, y = spot(*HOME[i]); rec, _ = npc_rec('namekboy', x, y, named['nm_kh%d' % i], kid_tint(k['robe']), k['look'] + '_home')
            spawns.append((FOUND + i, n, rec, 0, 0))
    for i, v in enumerate(VILLAGERS):
        if v['area'] == n: x, y = spot(*v['at']); rec, _ = npc_rec(v['sprite'], x, y, named['nm_v%d' % i], None, None); spawns.append((POSTGAME, n, rec, 0, 0))
    if n == HIGHLANDS:
        for i, k in enumerate(KIDS):                                 # out in the highlands until found, then gone
            x, y = spot(*k['at']); rec, idx = npc_rec('namekboy', x, y, named['nm_k%d' % i], kid_tint(k['robe']), k['look'])
            spawns.append((MET, n, rec, 0, FOUND + i)); spawns.append((FOUND + i, n, 0, idx, 0))
        for s, squad in enumerate(SQUADS):
            for j, at in enumerate(squad):
                k = STRAGGLER + 2 * s + j
                foe(SOLDIERS[s], at[0], at[1], 'set:%d & clear:%d' % (Q1_OPEN, k), k, 6 + 2 * s, False, 41)
        for at, sprite in (((150, 500), 'ptero2'), ((380, 140), 'trex'), ((690, 470), 'ptero2'), ((300, 540), 'trex'), ((900, 470), 'ptero2')):
            foe(sprite, at[0], at[1], 'set:%d' % POSTGAME, NOOP, 4, False, 41)


def door_lists(st):
    """The edge doors' lists: each warps to the edge it faces (the edges are worked out here, before install() needs them)."""
    import map_convert as MC
    from log1_areas import fits
    areas = {n: MC.Area(st.log1dir, n) for n in (LANDING, HIGHLANDS, VILLAGE)}
    for (fa, fs, fr), (ta, ts, tr) in PATHS:
        EDGES[(fa, fs)] = edge(areas[fa], fits, fs, *fr); EDGES[(ta, ts)] = edge(areas[ta], fits, ts, *tr)
    o = []
    for (fa, fs, fr), (ta, ts, tr) in PATHS:
        for (sa, ss), (da, ds) in (((fa, fs), (ta, ts)), ((ta, ts), (fa, fs))):
            o += ['list nm_door_%d_%s' % (sa, ss), 'set_flag %d' % NOOP, 'unless_flag %d nm_d_%d_%s' % (POSTGAME, sa, ss)] + st.warp(da, *EDGES[(da, ds)][1])
            o += ['label nm_d_%d_%s' % (sa, ss), 'stop']
    return o
