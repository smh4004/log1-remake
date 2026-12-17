"""Cuts the second trailer (to the 8-bit cover of DBZ's Funimation theme the owner chose) from tools/trailer_capture.py's and
tools/trailer2_capture.py's clips, in 1080p. Cuts and words follow the song's bars: 170 beats a minute, four to the bar, from 0.10 s.

    python3 tools/trailer2_render.py <clips> sheet <png>                 three frames (first, middle, last) of every shot
    python3 tools/trailer2_render.py <clips> shots <workdir> [budget s]  renders shots not done yet, stopping after the time budget
    python3 tools/trailer2_render.py <clips> final <workdir> <song> <mp4>  joins the shots and adds the song

The song: the intro swells to bar 3, drums come in, the theme at bar 5, a busy bridge from bar 28, the climax at bar 35, the last chord at
bar 39 (55.15 s), silence by 58 s. The trailer runs the song's whole minute.
"""
import os, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W, H, FPS = 1920, 1080, 30
FONT = next(p for p in ('/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf') if os.path.exists(p))
BAR = 60 / 170.04 * 4
b = lambda n: round(0.10 + n * BAR, 3)
START = b(3)                                                                # the drums come in: cuts flash and shake from here
END = 60.0
ORANGE = (255, 140, 20)
HALF = BAR / 2

# start, end, clip, first frame, view, text, text size. A clip of None is black.
SHOTS = [
    (0, b(2), 'ssj', 560, 'full', 'YOU BEAT FRIEZA.', 104),
    (b(2), b(3), 'fly_map', 100, 'full', 'YOU SAVED THE WORLD.', 104),
    (b(3), b(4), 'new_boot', 165, 'full', "THINK IT'S OVER?", 110),
    (b(4), b(5), None, 0, 'black', 'THINK AGAIN.', 170),
    (b(5), b(6), 'cooler1', 175, 'full', 'COOLER', 140),
    (b(6), b(7), 'cooler2', 150, 'full', '...AND HIS FINAL FORM', 96),
    (b(7), b(8), 'turles3', 40, 'full', 'TURLES', 140),
    (b(8), b(9), 'slug2', 160, 'full', 'LORD SLUG', 140),
    (b(9), b(10), 'turles1', 75, 'full', 'GREAT APE GOHAN', 110),
    (b(10), b(11), 'bardock_crew', 20, 'full', 'BARDOCK', 140),
    (b(11), b(12), 'bardock1', 100, 'full', 'DODORIA. PLANET VEGETA.', 90),
    (b(12), b(13), 'slug_crew', 100, 'full', 'THEIR CREWS', 120),
    (b(13), b(14), 'turles_crew', 20, 'full', None, 0),
    (b(14), b(15), 'switch', 58, 'fitlow', 'SWITCH FIGHTERS ANY TIME', 84),
    (b(15), b(16), 'vegeta', 60, 'full', 'VEGETA', 140),
    (b(16), b(17), 'piccolo', 60, 'full', 'PICCOLO', 140),
    (b(17), b(18), 'krillin', 150, 'full', 'KRILLIN', 140),
    (b(18), b(19), 'instant', 70, 'fit', 'INSTANT TRANSMISSION', 96),
    (b(19), b(20), 'yardrat', 60, 'full', 'LEARNED ON YARDRAT', 104),
    (b(20), b(21), None, 0, 'black', 'RETURN TO NAMEK', 130),
    (b(21), b(22), 'highlands', 2, 'full', 'ALL-NEW MAPS', 110),
    (b(22), b(23), 'village', 150, 'full', "ELDER MOORI'S VILLAGE", 96),
    (b(23), b(24), 'porunga', 290, 'fit', 'PORUNGA. THREE WISHES.', 92),
    (b(24), b(26), 'cooler2', 215, 'full', None, 0),
    (b(26), b(27), 'turles1', 110, 'full', None, 0),
    (b(27), b(28), 'bardock_crew', 90, 'full', None, 0),
    (b(28), b(29), 'ape', 1380, 'fit', 'PLUS THE WHOLE ORIGINAL STORY', 84),
    (b(29), b(30), 'fly_namek', 0, 'full', 'FLY TO NAMEK', 110),
    (b(30), b(31), 'fight_base', 120, 'full', 'REAL FIGHTS', 120),
    (b(31), b(32), 'ssj', 306, 'full', 'SUPER SAIYAN', 120),
    (b(32), b(33), 'cooler_crew', 60, 'full', None, 0),
    (b(33), b(35), 'turles_crew', 120, 'full', "ON BUU'S FURY'S ENGINE", 96),
] + [(round(b(35) + k * HALF, 3), round(b(35) + (k + 1) * HALF, 3), c, f, 'full', None, 0) for k, (c, f) in enumerate(
    (('cooler2', 260), ('slug2', 200), ('turles3', 230), ('bardock1', 120), ('vegeta', 130), ('piccolo', 80), ('krillin', 180), ('turles1', 90)))] + [
    (b(39), END, 'new_title', 10, 'end', None, 0),
]
OUT_NOW = b(40)                                                             # a beat into the last chord


def font(size): return ImageFont.truetype(FONT, size)


def text_layer(text, size, glow=ORANGE, italic=True):
    """White italic text with a black edge and a coloured glow, as a padded RGBA array."""
    while font(size).getlength(text) > W - 160: size -= 4
    f = font(size); w = int(f.getlength(text)) + 160; h = int(size * 1.6) + 80
    t = Image.new('L', (w, h), 0); ImageDraw.Draw(t).text((80, 40), text, 255, font=f)
    if italic: t = t.transform((w, h), Image.AFFINE, (1, 0.18, -0.18 * h / 2, 0, 1, 0), Image.BILINEAR)
    edge = t.filter(ImageFilter.MaxFilter(9)); g = edge.filter(ImageFilter.GaussianBlur(14))
    a = np.asarray(t, float) / 255; e = np.asarray(edge, float) / 255; gl = np.asarray(g, float) / 255 * 0.9
    rgb = np.zeros((h, w, 3)); rgb[...] = np.array(glow) * (gl > 0)[..., None]; alpha = np.maximum(gl, e)
    rgb = rgb * (1 - e[..., None]); rgb = rgb * (1 - a[..., None]) + 255 * a[..., None]; alpha = np.maximum(alpha, a)
    return rgb, alpha


def paste(frame, layer, cx, cy, scale=1.0, fade=1.0):
    rgb, alpha = layer
    if scale != 1.0:
        h, w = alpha.shape; nh, nw = int(h * scale), int(w * scale); ys = (np.arange(nh) / scale).astype(int).clip(0, h - 1); xs = (np.arange(nw) / scale).astype(int).clip(0, w - 1)
        rgb = rgb[ys][:, xs]; alpha = alpha[ys][:, xs]
    h, w = alpha.shape; x0, y0 = cx - w // 2, cy - h // 2; xa, ya = max(0, x0), max(0, y0); xb, yb = min(W, x0 + w), min(H, y0 + h)
    a = alpha[ya - y0:yb - y0, xa - x0:xb - x0, None] * fade
    frame[ya:yb, xa:xb] = frame[ya:yb, xa:xb] * (1 - a) + rgb[ya - y0:yb - y0, xa - x0:xb - x0] * a


class Clips:
    def __init__(self, d): self.d, self.c = d, {}
    def n(self, name):
        if name not in self.c: self.c[name] = len([f for f in os.listdir(os.path.join(self.d, name)) if f.startswith('f') and f.endswith('.png')])
        return self.c[name]
    def get(self, name, i): return np.asarray(Image.open(os.path.join(self.d, name, 'f%05d.png' % min(i, self.n(name) - 1))).convert('RGB'))


def zoomed(src, z, cx=0.5, cy=0.5, dx=0, dy=0):
    """Nearest-neighbour: the pixels stay crisp. z is screen pixels per game pixel."""
    sw, sh = W / z, H / z; x0 = (240 - sw) * cx + dx / z; y0 = (160 - sh) * cy + dy / z
    xs = (x0 + np.arange(W) / z).astype(int).clip(0, 239); ys = (y0 + np.arange(H) / z).astype(int).clip(0, 159); return src[ys][:, xs]


def backdrop(src):
    """The frame blown up, blurred and dimmed, behind a shot that shows the whole game screen."""
    return np.asarray(Image.fromarray(src).resize((W // 8, H // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR), float) * 0.3


BAND = np.clip(1.25 - np.maximum(0, np.arange(H) - H * 0.6) / (H * 0.4) * 1.0, 0.35, 1)[:, None, None]


def render(sh, k, n, clips, layers):
    t0, t1, clip, first, view, text, size = sh; p = k / max(1, n - 1); live = t0 >= START - 0.01
    src = clips.get(clip, first + k) if clip else None; f = np.zeros((H, W, 3))
    shake = max(0, 6 - k) * 3 if live else 0; dx, dy = (shake * (-1) ** k, shake * (-1) ** (k // 2)) if view in ('full', 'fit', 'fitlow') else (0, 0)
    if view == 'full': f = zoomed(src, 8 + (0.35 if live else 0.6) * p, 0.5, 0.5, dx, dy).astype(float)
    elif view in ('fit', 'fitlow'):                                       # the whole screen; fitlow: words below it, off the game's own title
        f = backdrop(src); z = 6.75; im = zoomed(src, z, 0.5, 0.5); x0 = (W - int(240 * z)) // 2; f[:, x0:W - x0] = im[:, x0:W - x0]; f = np.roll(f, (dy, dx), (0, 1))
    elif view == 'end':
        tt = t0 + k / FPS; f = backdrop(src) * 0.8 * min(1, k / 12 + 0.3)
        paste(f, layers['end1'], W // 2, 330); paste(f, layers['end2'], W // 2, 480)
        tn = tt - OUT_NOW
        if tn >= 0:
            s = 1 + max(0, 0.7 - tn * 7); paste(f, layers['out'], W // 2, 720, s)
            if tn < 0.25: f = f + (255 - f) * (1 - tn / 0.25)
        paste(f, layers['legal'], W // 2, 1010, 1.0, min(1, k / 30))
        if tt > END - 1.5: f = f * max(0, (END - tt) / 1.5)
    if text:
        s = 1 + max(0, 0.45 - k * 0.09) if live else 1.0; fade = 1 if live else min(1, k / 10)
        if view in ('full', 'fitlow'): f = f * BAND                        # a shadow for the words to sit on
        paste(f, layers[text], W // 2, H // 2 if view == 'black' else 120 if view == 'fit' else H - 180, s, fade)
    if not live:                                                            # the intro: fades in from black, no flash
        if t0 == 0: f = f * min(1, k / 20)
    elif view != 'end' and k < 5: f = f + (255 - f) * (1 - k / 5) * 0.9      # each cut lands with a white flash
    if view == 'black': f = f * min(1, (n - k) / 4)
    return np.clip(f, 0, 255).astype(np.uint8)


LEGAL = 'A fan project. Not affiliated with or endorsed by the rights holders.'


def layers_for():
    L = {s[5]: text_layer(s[5], s[6]) for s in SHOTS if s[5]}
    L['end1'] = text_layer('LEGACY OF GOKU', 130, ORANGE); L['end2'] = text_layer('REMAKE', 90, (40, 120, 255)); L['out'] = text_layer('OUT NOW', 190, (255, 60, 20))
    f = font(30); w = int(f.getlength(LEGAL)) + 40; t = Image.new('L', (w, 70), 0); ImageDraw.Draw(t).text((20, 15), LEGAL, 200, font=f); a = np.asarray(t, float) / 255; L['legal'] = (np.full((70, w, 3), 255.0), a)
    return L


def frames(sh): return round(sh[1] * FPS) - round(sh[0] * FPS)


if __name__ == '__main__':
    FF = os.environ.get('FFMPEG', 'ffmpeg')
    d, mode = sys.argv[1], sys.argv[2]; clips = Clips(d)
    if mode == 'sheet':                                                     # first, middle and last frame of every shot, three shots a row
        L = layers_for(); tw, th = 213, 120; per = 3; rows = (len(SHOTS) + per - 1) // per
        S = Image.new('RGB', (tw * 3 * per + 12 * per, (th + 16) * rows), (40, 40, 40)); dr = ImageDraw.Draw(S)
        for i, sh in enumerate(SHOTS):
            n = frames(sh); x0 = (i % per) * (tw * 3 + 12); y0 = (i // per) * (th + 16)
            dr.text((x0 + 2, y0 + 1), '%d %s %s' % (i, sh[2], sh[3]), fill=(255, 220, 0))
            for j, k in enumerate((1, n // 2, n - 1)):
                S.paste(Image.fromarray(render(sh, k, n, clips, L)).resize((tw, th)), (x0 + j * tw, y0 + 16))
        S.save(sys.argv[3])
    elif mode == 'shots':
        work = sys.argv[3]; os.makedirs(work, exist_ok=True); budget = float(sys.argv[4]) if len(sys.argv) > 4 else 1e9; t_ = time.time(); L = layers_for()
        for i, sh in enumerate(SHOTS):
            out = os.path.join(work, 's%02d.mp4' % i)
            if os.path.exists(out): continue
            if time.time() - t_ > budget: print('stopped at', i); sys.exit(0)
            n = frames(sh); tmp = out + '.tmp.mp4'
            p = subprocess.Popen([FF, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
            for k in range(n): p.stdin.write(render(sh, k, n, clips, L).tobytes())
            p.stdin.close(); p.wait(); os.replace(tmp, out); print(i, n, round(time.time() - t_), flush=True)
        print('all shots done')
    elif mode == 'final':
        work, song, mp4 = sys.argv[3:6]; lst = os.path.join(work, 'list.txt'); open(lst, 'w').write(''.join("file 's%02d.mp4'\n" % i for i in range(len(SHOTS))))
        subprocess.check_call([FF, '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', song, '-filter_complex', '[1:a]atrim=0:%.3f,afade=t=out:st=%.3f:d=1.5,aresample=48000[o]' % (END, END - 1.5),
                               '-map', '0:v', '-map', '[o]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', mp4])
        print('done', mp4)
