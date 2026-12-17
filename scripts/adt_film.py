"""Turns the evidence of a session into a film (GIF, and MP4 when ffmpeg exists): a PC with the Python window open and the app inside it.

The app pictures are the real screenshots of the session; the desktop, the window frame and the step list are drawn around them.
"""
import json, os, shutil, subprocess, sys, textwrap
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

TXT = {'en': dict(title='Python %s - live test', run='RUNNING', done='FINISHED', steps='Steps', ok='checks passed', bad='checks failed', start='App started', none='no checks'),
       'pt-BR': dict(title='Python %s - teste ao vivo', run='EXECUTANDO', done='CONCLUÍDO', steps='Passos', ok='conferências aprovadas', bad='conferências reprovadas',
                     start='Aplicação iniciada', none='sem conferências')}
QUIET = ('windows', 'tree', 'wait', 'get_text')
FONTS = {}


def font(size, name='segoeui.ttf'):
    if (size, name) not in FONTS:
        path = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts', name)
        FONTS[size, name] = ImageFont.truetype(path if os.path.exists(path) else 'arial.ttf', size)
    return FONTS[size, name]


def records(session):
    with open(os.path.join(session, 'steps.jsonl'), encoding='utf-8') as f:
        return [r for r in map(json.loads, f) if r['step']['action'] not in QUIET or not r['ok']]


def name(step, t):
    if step.get('note'):
        return step['note']
    if step['action'] == 'start':
        return t['start']
    tg = step.get('target') or {}
    what = tg.get('near') or tg.get('text') or tg.get('class') or tg.get('id') or ' > '.join(step.get('path', [])) or step.get('reason') or step.get('window') or step.get('value') or ''
    return (step['action'] + ' ' + str(what)).strip()


def console(recs, w, h, lang='en', running=True):
    """the step list, as the Python window shows it"""
    t = TXT.get(lang, TXT['en'])
    im = Image.new('RGB', (w, h), (11, 17, 28))
    d = ImageDraw.Draw(im)
    d.text((20, 16), '> python adt.py step', font=font(14, 'consola.ttf'), fill=(124, 196, 255))
    color = (250, 190, 40) if running else (52, 199, 120)
    d.ellipse((20, 49, 30, 59), fill=color)
    d.text((38, 43), t['run'] if running else t['done'], font=font(14, 'segoeuib.ttf'), fill=color)
    rows = []
    for r in recs:
        for i, line in enumerate(textwrap.wrap(name(r['step'], t), (w - 60) // 7)[:2] or ['']):
            rows.append((r if i == 0 else None, line, r is recs[-1]))
    for k, (r, line, current) in enumerate(rows[-((h - 140) // 25):]):
        y = 78 + k * 25
        if current and running:
            d.rectangle((8, y - 2, w - 8, y + 23), fill=(27, 44, 74))
        if r:
            d.ellipse((19, y + 3, 33, y + 17), fill=(52, 199, 120) if r['ok'] else (240, 85, 75))
            if r['ok']:
                d.line([(22, y + 10), (25, y + 13), (30, y + 7)], fill=(11, 17, 28), width=2)
            else:
                d.line([(23, y + 7), (29, y + 13)], fill=(255, 255, 255), width=2)
                d.line([(29, y + 7), (23, y + 13)], fill=(255, 255, 255), width=2)
        d.text((42, y), line, font=font(14), fill=(255, 255, 255) if current else (176, 190, 212))
    checks = [r for r in recs if r['step']['action'] == 'check']
    bad = sum(not r['ok'] for r in checks)
    d.line((0, h - 48, w, h - 48), fill=(34, 48, 72))
    d.text((20, h - 35), '%d %s' % (bad or len(checks), t['bad'] if bad else t['ok']) if checks else t['none'], font=font(14, 'segoeuib.ttf'),
           fill=(240, 85, 75) if bad else (52, 199, 120) if checks else (130, 145, 170))
    return im


def picture(session, shot, w, h):
    if not shot or not os.path.exists(os.path.join(session, 'shots', shot)):
        return None
    with Image.open(os.path.join(session, 'shots', shot)) as a:
        a = a.convert('RGB')
    k = min(w / a.width, h / a.height, 1)
    return a if k == 1 else a.resize((int(a.width * k), int(a.height * k)), Image.LANCZOS)


def body(session, recs, shot, w, h, lang='en'):
    """live mirror: step list + app, in one real window"""
    im = Image.new('RGB', (w, h), (20, 30, 48))
    im.paste(console(recs, 330, h, lang), (0, 0))
    a = picture(session, shot, w - 378, h - 48)
    if a:
        im.paste(a, (330 + (w - 330 - a.width) // 2, (h - a.height) // 2))
    return im


def wallpaper(source, size):
    """None = drawn; 'current' = the wallpaper of this PC (never its icons or open windows); or the path of a picture"""
    if source == 'current':
        source = os.path.join(os.environ.get('APPDATA', ''), r'Microsoft\Windows\Themes\TranscodedWallpaper')
    if source:
        with Image.open(source) as im:
            return ImageOps.fit(im.convert('RGB'), size, Image.LANCZOS)
    W, H = size
    im = Image.linear_gradient('L').resize(size)
    im = Image.merge('RGB', [im.point(lambda v, a=a, b=b: int(a + (b - a) * v / 255)) for a, b in ((18, 46), (52, 120), (112, 190))])
    ImageDraw.Draw(im).ellipse((W - 700, -420, W + 280, 560), fill=(32, 82, 150))
    return im


def window(im, inner, x, y, r=8):
    """pastes one window with rounded corners and shadow"""
    w, h = inner.size
    sh = Image.new('L', (w + 80, h + 80), 0)
    ImageDraw.Draw(sh).rounded_rectangle((40, 48, w + 40, h + 48), r, fill=150)
    im.paste((0, 0, 0), (x - 40, y - 40), sh.filter(ImageFilter.GaussianBlur(16)))
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    im.paste(inner, (x, y), m)


def taskbar(im, active):
    W, H = im.size
    im.paste(im.crop((0, H - 48, W, H)).filter(ImageFilter.GaussianBlur(24)).point(lambda v: int(v * .35 + 12)), (0, H - 48))
    d, cx = ImageDraw.Draw(im), W // 2 - 60
    for k in range(4):
        d.rectangle((cx + (k % 2) * 12, H - 36 + (k // 2) * 12, cx + 10 + (k % 2) * 12, H - 26 + (k // 2) * 12), fill=(96, 176, 255))
    python_icon(d, cx + 52, H - 37, 26)
    d.rounded_rectangle((cx + 57, H - 5, cx + 73, H - 3), 1, fill=(96, 176, 255))
    if active:
        d.rounded_rectangle((cx + 104, H - 37, cx + 130, H - 11), 5, fill=(30, 90, 168), outline=(160, 200, 255))
        d.text((cx + 117, H - 24), active[0].upper(), font=font(16, 'segoeuib.ttf'), fill=(255, 255, 255), anchor='mm')
        d.rounded_rectangle((cx + 109, H - 5, cx + 125, H - 3), 1, fill=(96, 176, 255))


def desktop(wall, text, app, title, app_name):
    """a PC: wallpaper, the Python window at the left and the app in its own window, not maximized"""
    im = wall.copy()
    W, H = im.size
    py = Image.new('RGB', (text.width, text.height + 34), (32, 41, 58))
    d = ImageDraw.Draw(py)
    python_icon(d, 11, 8, 18)
    d.text((38, 7), title, font=font(14), fill=(226, 233, 245))
    bx = py.width
    d.line((bx - 84, 17, bx - 75, 17), fill=(200, 210, 225))
    d.rectangle((bx - 54, 12, bx - 45, 21), outline=(200, 210, 225))
    d.line((bx - 24, 12, bx - 15, 21), fill=(200, 210, 225))
    d.line((bx - 15, 12, bx - 24, 21), fill=(200, 210, 225))
    py.paste(text, (0, 34))
    window(im, py, 48, (H - 48 - py.height) // 2)
    if app:
        left = 48 + py.width + 40
        window(im, app, left + (W - left - 48 - app.width) // 2, (H - 48 - app.height) // 2)
    taskbar(im, app_name if app else '')
    return im


def python_icon(d, x, y, s):
    d.rounded_rectangle((x, y, x + s * .66, y + s * .62), s // 5, fill=(62, 124, 180))
    d.rounded_rectangle((x + s * .34, y + s * .38, x + s, y + s), s // 5, fill=(255, 212, 64))


def terminal(text, w=1240):
    """the Python window with a command and its answer"""
    h = max(360, 110 + 39 * sum(len(textwrap.wrap(x, 78, subsequent_indent='    ')) or 1 for x in str(text).split('\n')))
    im = Image.new('RGB', (w, h), (11, 17, 28))
    d, y = ImageDraw.Draw(im), 68
    d.rectangle((0, 0, w, 40), fill=(32, 40, 56))
    python_icon(d, 14, 10, 20)
    d.text((44, 20), 'Python', font=font(15), fill=(214, 224, 240), anchor='lm')
    for line in str(text).split('\n'):
        command = line.startswith('> ')
        for part in textwrap.wrap(line, 78, subsequent_indent='    ', drop_whitespace=False) or ['']:
            d.text((32, y), part, font=font(26, 'consola.ttf'), fill=(124, 196, 255) if command else (206, 218, 236))
            y += 39
    return im


def motion(r, fps):
    """the recorded movement of a step at its real speed, with at most fps pictures per second"""
    m = r.get('motion') or {}
    names, real = m.get('files', []), m.get('fps') or 10
    count = int(len(names) / real * fps)
    return [(names[min(int(i / fps * real), len(names) - 1)], 1 / fps) for i in range(count)]


def frames(session, lang, source=None, size=(1920, 1080)):
    recs, t = records(session), TXT.get(lang, TXT['en'])
    wall, title = wallpaper(source, size), t['title'] % sys.version.split()[0]
    with open(os.path.join(session, 'config.json'), encoding='utf-8') as f:
        app_name = os.path.basename(json.load(f)['exe'].rstrip('/'))
    side, high = 420, 760

    def frame(part, shot, running=True):
        return desktop(wall, console(part, side, high, lang, running), picture(session, shot, size[0] - side - 176, size[1] - 140), title, app_name)
    yield frame([], None), 1.2                                             # only the desktop and Python, before the app opens
    for i, r in enumerate(recs):
        for k, secs in (('before', 1.0), ('motion', 0), ('shot', 1.0 if r['step']['action'] == 'set_text' else 1.6)):
            if k == 'motion':
                for p, s in motion(r, 5):
                    yield frame(recs[:i + 1], p), s
            elif r.get(k):
                yield frame(recs[:i + 1], r[k]), secs
    if recs:
        yield frame(recs, recs[-1].get('shot'), False), 3.0


def ffmpeg():
    exe = os.environ.get('ADT_FFMPEG') or shutil.which('ffmpeg')
    if not exe:
        try:
            import imageio_ffmpeg
            exe = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            return None
    return exe


def build(session, out, lang='en', source=None, width=1280):
    """writes out.gif (always) and out.mp4 (when ffmpeg is available)"""
    fs = list(frames(session, lang, source))
    if len(fs) < 2:
        raise ValueError('the session has no pictures')
    small = [f.resize((width, f.height * width // f.width), Image.LANCZOS) for f, _ in fs]
    pal = Image.new('RGB', (width, small[0].height * 3))
    for i, k in enumerate((0, len(small) // 2, len(small) - 1)):
        pal.paste(small[k], (0, i * small[0].height))
    pal = pal.quantize(128, dither=Image.Dither.NONE)                     # one palette for all frames: smaller file, no flicker
    g = [s.quantize(palette=pal, dither=Image.Dither.NONE) for s in small]
    g[0].save(out + '.gif', save_all=True, append_images=g[1:], duration=[int(s * 1000) for _, s in fs], loop=0, optimize=True)
    calm = [f for f, s in fs if s >= 1]                                    # not in the middle of a movement
    calm[len(calm) * 3 // 4].save(out + '.png')                             # one good frame, for paper and for PDF
    r = {'gif': out + '.gif', 'still': out + '.png', 'seconds': round(sum(s for _, s in fs), 1)}
    exe = ffmpeg()
    if exe:
        w, h = fs[0][0].size
        p = subprocess.Popen([exe, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (w, h), '-r', '10', '-i', '-', '-c:v', 'libx264',
                              '-pix_fmt', 'yuv420p', '-crf', '20', '-movflags', '+faststart', out + '.mp4'], stdin=subprocess.PIPE)
        for f, s in fs:
            for _ in range(round(s * 10)):
                p.stdin.write(f.tobytes())
        p.stdin.close()
        if p.wait() == 0:
            r['mp4'] = out + '.mp4'
    return r
