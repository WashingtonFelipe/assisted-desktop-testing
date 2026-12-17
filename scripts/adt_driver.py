"""Runs INSIDE the hidden desktop: starts the app, executes steps from <session>/cmd and records evidence.

It never moves the user's mouse or types on their keyboard: controls receive window messages or
UI Automation patterns, and pictures come from PrintWindow.
"""
import ctypes, json, os, re, shlex, socket, subprocess, sys, time, traceback, urllib.error, urllib.parse, urllib.request
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass
import adt_film, adt_proc, win32api, win32con, win32gui, win32process, win32ui
from PIL import Image, ImageChops, ImageDraw

S = sys.argv[1]
CFG = json.load(open(os.path.join(S, 'config.json'), encoding='utf-8'))
APP = None
# Words that usually mean "cannot be undone". Such a click needs "confirm": true in the step.
RISKY = re.compile(r'\b(delete|remove|erase|drop|purge|format|reset|send|submit|pay|transfer|publish|'
                   r'excluir|apagar|remover|deletar|eliminar|enviar|transmitir|pagar|estornar|borrar|supprimer|l[oö]schen)\b', re.I)
HOSTS = re.compile(r'^(Chrome_|Intermediate D3D|Qt\d|HwndWrapper|FLUTTER|SunAwt|GlassWndClass)', re.I)      # one native window that draws everything
LABELS = re.compile(r'static|label|groupbox|^(Text|Group|Pane|TitleBar|MenuBar|MenuItem)$', re.I)         # never what "near" looks for
NEWEST = [None, None]                                # the last two pictures without marks
VARS = {}                                            # values saved by "save", used as ${name} in later steps
NOTICES = []                                         # what the app complained about during the step (web pages: console and failed requests)
MOTION = {}                                          # frames of the step that asked for "record"
ORIGIN = [0, 0]                                      # screen position of the newest picture, so click_xy can use its coordinates
EDITS = re.compile(r'edit|memo|text|combo', re.I)
SYSTEM = re.compile(r'^(UAC.?Input.?Indicator|IME$|MSCTFIME|Default IME|tooltips_class32)', re.I)   # Windows adds these to any process
user32 = ctypes.windll.user32


class StepError(Exception):
    """a problem the agent can act on; anything else is reported with its traceback"""


def log(msg):
    with open(os.path.join(S, 'driver.log'), 'a', encoding='utf-8') as f:
        f.write(time.strftime('%H:%M:%S ') + msg + '\n')


def save(path, obj):
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(path + '.tmp', path)


def record(rec):
    with open(os.path.join(S, 'steps.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')


# ---------------------------------------------------------------- windows of the app under test only
def app_pids():
    return adt_proc.tree(APP.pid)


def ask(h, msg, wp=0, lp=0, ms=1500):
    """SendMessage with a time limit: a busy app cannot freeze the driver"""
    res = ctypes.c_size_t()
    ok = user32.SendMessageTimeoutW(ctypes.c_void_p(h), msg, ctypes.c_size_t(wp), lp, 2, ms, ctypes.byref(res))
    return res.value if ok else None


def text_of(h):
    buf = ctypes.create_unicode_buffer(4096)
    return buf.value if ask(h, win32con.WM_GETTEXT, 4096, buf) is not None else ''


def match_dpi(h):
    """use the app's own coordinates: on a 125% screen an old app and the driver would otherwise disagree"""
    try:
        user32.GetWindowDpiAwarenessContext.restype = ctypes.c_void_p
        user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(user32.GetWindowDpiAwarenessContext(ctypes.c_void_p(h))))
    except AttributeError:
        pass                                         # Windows older than 10


def push_aside(h):
    """--aside: the app runs on the desktop of the user, but beyond the edge of the monitors, where the graphics card still draws it"""
    edge = win32api.GetSystemMetrics(76) + win32api.GetSystemMetrics(78)    # left + width of all monitors together
    l, t, _, _ = win32gui.GetWindowRect(h)
    if l < edge:
        win32gui.SetWindowPos(h, 0, edge + 200 + max(l, 0) % 300, max(t, 0), 0, 0, 1 | 4 | 16)     # keeps size, order and the focus of the user


def blank(h):
    """a window that the graphics card draws comes out empty on a hidden desktop"""
    try:
        im = grab(h)[0].convert('L')
    except Exception:
        return False
    w, t = im.size
    low, high = im.crop((12, min(40, t // 3), w - 12, t - 12)).getextrema() if w > 60 and t > 80 else (0, 255)
    return high - low < 6


def top_windows():
    pids, r = app_pids(), []

    def cb(h, _):
        if win32gui.IsWindowVisible(h) and not win32gui.IsIconic(h) and win32process.GetWindowThreadProcessId(h)[1] in pids:
            l, t, rr, b = win32gui.GetWindowRect(h)
            if rr - l > 1 and b - t > 1 and not SYSTEM.search(win32gui.GetClassName(h)):
                r.append(h)
        return True
    win32gui.EnumWindows(cb, None)
    if r:
        match_dpi(r[0])
    if CFG.get('aside'):
        for h in r:
            push_aside(h)
    return r                                         # front to back


def describe(h):
    return {'title': text_of(h), 'class': win32gui.GetClassName(h), 'enabled': bool(win32gui.IsWindowEnabled(h))}


def same(pattern, value):
    """exact match ignoring case and '&' accelerators; start with 're:' for a regular expression"""
    value = (value or '').replace('&', '')
    if pattern.startswith('re:'):
        return re.search(pattern[3:], value, re.I) is not None
    return pattern.replace('&', '').strip().lower() == value.strip().lower()


def usable(top):
    return bool(win32gui.IsWindowEnabled(top))


def window(step):
    tops = top_windows()
    if not tops:
        raise StepError('the app has no visible window')
    w = step.get('window')
    if not w:
        return next((h for h in tops if win32gui.IsWindowEnabled(h)), tops[0])
    for h in tops:
        if same(w, text_of(h)) or same(w, win32gui.GetClassName(h)):
            return h
    raise StepError('window %r not found; open windows: %s' % (w, [(text_of(h), win32gui.GetClassName(h)) for h in tops]))


# ---------------------------------------------------------------- controls: one view over win32 and UI Automation
class Win32Control:
    def __init__(self, h):
        self.h, self.cls, self.name = h, win32gui.GetClassName(h), text_of(h)
        self.auto_id, self.rect, self.enabled = str(win32gui.GetDlgCtrlID(h)), win32gui.GetWindowRect(h), bool(win32gui.IsWindowEnabled(h))

    def text(self):
        return text_of(self.h)

    def notify(self, code):
        parent = win32gui.GetParent(self.h)
        if parent:                                   # many toolkits only react to the notification sent to the parent
            ask(parent, win32con.WM_COMMAND, (code << 16) | (win32gui.GetDlgCtrlID(self.h) & 0xFFFF), self.h, 5000)

    def click(self):
        if re.search(r'button|btn|checkbox|radio', self.cls, re.I):
            win32gui.PostMessage(self.h, win32con.BM_CLICK, 0, 0)          # posted: a modal dialog must not block us
            return 'BM_CLICK'
        l, t, r, b = self.rect
        post_click(self.h, (r - l) // 2, (b - t) // 2)
        return 'mouse message'

    def set_text(self, v):
        ask(self.h, win32con.WM_SETTEXT, 0, ctypes.c_wchar_p(v), 5000)
        self.notify(win32con.EN_CHANGE)
        return 'WM_SETTEXT'

    def select(self, v):
        i = ask(self.h, win32con.CB_FINDSTRINGEXACT, ctypes.c_size_t(-1).value, ctypes.c_wchar_p(v))
        if i is None or i > 0x7FFFFFFF:
            raise StepError('item %r not found in the list' % v)
        ask(self.h, win32con.CB_SETCURSEL, i)
        self.notify(win32con.CBN_SELCHANGE)
        return 'CB_SETCURSEL'


class UiaControl:
    def __init__(self, w):
        e = w.element_info
        r = e.rectangle
        self.w, self.cls, self.name, self.auto_id = w, e.control_type or e.class_name, e.name or '', e.automation_id or ''
        self.rect, self.enabled = (r.left, r.top, r.right, r.bottom), bool(e.enabled)

    def text(self):
        try:
            return self.w.iface_value.CurrentValue
        except Exception:
            return self.name

    def click(self):
        w = self.w
        for name, call in (('invoke', lambda: w.iface_invoke.Invoke()), ('toggle', lambda: w.iface_toggle.Toggle()),
                           ('select', lambda: w.iface_selection_item.Select()), ('expand', lambda: w.iface_expand_collapse.Expand())):
            try:
                call()
                return 'UIA ' + name
            except Exception:
                continue
        raise StepError('this control offers no UI Automation action; try "backend": "win32"')

    def set_text(self, v):
        self.w.iface_value.SetValue(v)
        return 'UIA SetValue'

    def select(self, v):
        self.w.iface_expand_collapse.Expand()
        for c in self.w.descendants():
            if same(v, c.element_info.name):
                c.iface_selection_item.Select()
                self.w.iface_expand_collapse.Collapse()
                return 'UIA SelectionItem'
        raise StepError('item %r not found in the list' % v)


def win32_controls(top):
    r = []

    def cb(h, _):
        if win32gui.IsWindowVisible(h):
            r.append(Win32Control(h))
        return True
    try:
        win32gui.EnumChildWindows(top, cb, None)
    except win32gui.error:
        pass                                         # no children
    return r


def uia_controls(top):
    from pywinauto.uia_element_info import UIAElementInfo
    from pywinauto.controls.uiawrapper import UIAWrapper
    return [UiaControl(c) for c in UIAWrapper(UIAElementInfo(top)).descendants()]


def controls(top, backend=None):
    backend = backend or CFG['backend']
    if backend == 'uia':
        return uia_controls(top)
    r = win32_controls(top)
    task_dialog = any(c.cls == 'DirectUIHWND' for c in r) and not any(EDITS.search(c.cls) for c in r)      # only its buttons are native: the message is drawn
    if backend == 'win32' or (not task_dialog and any(c.name and not HOSTS.search(c.cls) for c in r)):
        return r
    return uia_controls(top) or r                    # WPF, Qt, Electron... draw everything inside one native window


def reading_order(c):
    return c.rect[1] // 8, c.rect[0]


def find(step):
    t = step.get('target') or {}
    if not t:
        raise StepError('the step needs "target", for example {"text": "Save"} or {"class": "Edit", "index": 0}')
    deadline = time.time() + step.get('wait', 5)
    while True:
        top = window(step)
        cs = controls(top, step.get('backend'))
        hit = [c for c in cs if ('text' not in t or same(t['text'], c.name)) and ('class' not in t or same(t['class'], c.cls))
               and ('id' not in t or str(t['id']) == c.auto_id)]
        hit.sort(key=reading_order)
        if 'near' in t:                                                    # field beside or below a visible label
            lab = next((c for c in cs if same(t['near'], c.name)), None)
            hit = [] if not lab else sorted((c for c in hit if c is not lab and not LABELS.search(c.cls) and c.rect[0] >= lab.rect[0] - 12 and c.rect[1] >= lab.rect[1] - 12),
                                            key=lambda c: abs(c.rect[1] - lab.rect[1]) * 2 + abs(c.rect[0] - lab.rect[0]))
        if len(hit) > 1 and 'index' not in t:                              # a button and the text drawn on it are one thing for the reader
            real = [c for c in hit if not LABELS.search(c.cls)]
            hit = real if len(real) == 1 else hit
        i = t.get('index', 0)
        if len(hit) > i:
            if len(hit) > 1 and 'index' not in t and 'near' not in t:
                raise StepError('%d controls match %s; add "index", "class", "id" or "near"' % (len(hit), t))
            return top, hit[i]
        if time.time() > deadline:
            raise StepError('control %s not found in %r; run {"action": "tree"}' % (t, text_of(top)))
        time.sleep(0.3)


def post_click(h, x, y):
    p = win32api.MAKELONG(max(x, 0), max(y, 0))
    win32gui.PostMessage(h, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, p)
    win32gui.PostMessage(h, win32con.WM_LBUTTONUP, 0, p)


# ---------------------------------------------------------------- evidence
def grab(h):
    l, t, r, b = win32gui.GetWindowRect(h)
    hdc = win32gui.GetWindowDC(h)
    dc = win32ui.CreateDCFromHandle(hdc)
    mdc = dc.CreateCompatibleDC()
    bmp = win32ui.CreateBitmap()
    bmp.CreateCompatibleBitmap(dc, r - l, b - t)
    mdc.SelectObject(bmp)
    try:
        user32.PrintWindow(h, mdc.GetSafeHdc(), 2)                         # 2 = full content, needed by GPU-drawn windows
        i = bmp.GetInfo()
        return trim(Image.frombuffer('RGB', (i['bmWidth'], i['bmHeight']), bmp.GetBitmapBits(True), 'raw', 'BGRX', 0, 1).copy(), h, l, t)
    finally:
        win32gui.DeleteObject(bmp.GetHandle())
        mdc.DeleteDC()
        dc.DeleteDC()
        win32gui.ReleaseDC(h, hdc)


def trim(im, h, l, t):
    """cut the invisible resize border that Windows 10/11 returns as black strips"""
    cx, _ = win32gui.ClientToScreen(h, (0, 0))
    b = cx - l
    if not 2 < b < 24:
        return im, (l, t)
    w, hh = im.size
    black = lambda box: im.crop(box).getextrema() == ((0, 0),) * 3
    x0 = b - 1 if black((0, hh // 3, b - 1, hh - 1)) else 0
    x1 = w - b + 1 if black((w - b + 1, hh // 3, w, hh - 1)) else w
    y1 = hh - b + 1 if black((0, hh - b + 1, w, hh)) else hh
    return im.crop((x0, 0, x1, y1)), (l + x0, t)


def shot(n, label, only=None, mark=None):
    parts = []
    for h in reversed([only] if only else top_windows()):
        try:
            parts.append(grab(h))
        except Exception:
            continue                                                       # the window closed meanwhile
    if not parts:
        return None
    x0, y0 = min(p[1][0] for p in parts), min(p[1][1] for p in parts)
    ORIGIN[:] = x0, y0
    x1, y1 = max(p[1][0] + p[0].width for p in parts), max(p[1][1] + p[0].height for p in parts)
    img = Image.new('RGB', (x1 - x0, y1 - y0), (226, 229, 234))
    for im, (l, t) in parts:
        img.paste(im, (l - x0, t - y0))
    NEWEST[:] = NEWEST[1], img.copy() if mark else img
    if mark:
        l, t, r, b = mark
        ImageDraw.Draw(img).rectangle((l - x0 - 3, t - y0 - 3, r - x0 + 3, b - y0 + 3), outline=(220, 38, 38), width=3)
    name = '%03d_%s.png' % (n, label)
    img.save(os.path.join(S, 'shots', name))
    return name


# ---------------------------------------------------------------- actions
def after_click(r, n):
    """a click that changes nothing usually missed: say so instead of reporting success"""
    r['shot'] = shot(n, 'after')
    a, b = NEWEST
    if a and b and a.size == b.size and sum(ImageChops.difference(a.convert('L'), b.convert('L')).histogram()[12:]) < 60:
        r['warning'] = 'nothing changed on the screen: the click may have missed. If the button is drawn inside a bigger panel (see the red frame), use click_xy on it'
    return r


def guard(step, label):
    if RISKY.search((label or '').replace('&', '')) and not step.get('confirm'):
        raise StepError('%r looks irreversible. Check the screenshot and the record, then repeat with "confirm": true' % label)


def native_menu(step):
    top, path = window(step), step['path']
    h, item = win32gui.GetMenu(top), None
    if not h:
        raise StepError('this window has no native menu; click the menu control or its shortcut button instead')
    for depth, name in enumerate(path):
        ask(top, win32con.WM_INITMENUPOPUP, h, depth)                      # lets the app enable or disable its items
        for i in range(win32gui.GetMenuItemCount(h)):
            buf = ctypes.create_unicode_buffer(256)
            user32.GetMenuStringW(h, i, buf, 256, win32con.MF_BYPOSITION)
            if same(name, buf.value.split('\t')[0]):
                break
        else:
            raise StepError('menu item %r not found' % name)
        if user32.GetMenuState(h, i, win32con.MF_BYPOSITION) & 3 and depth == len(path) - 1:
            raise StepError('menu item %r is disabled' % name)
        item, h = win32gui.GetMenuItemID(h, i), win32gui.GetSubMenu(h, i) or h
    guard(step, path[-1])
    win32gui.PostMessage(top, win32con.WM_COMMAND, item, 0)
    return 'menu command'


KEYS = {'ENTER': 13, 'ESC': 27, 'TAB': 9, 'UP': 38, 'DOWN': 40, 'LEFT': 37, 'RIGHT': 39, 'PGUP': 33, 'PGDN': 34, 'HOME': 36, 'END': 35,
        'DELETE': 46, 'BACKSPACE': 8, 'SPACE': 32, **{'F%d' % i: 111 + i for i in range(1, 13)}}


def focused(top):
    """keyboard focus inside the app thread (a hidden desktop has no foreground window)"""
    class GTI(ctypes.Structure):
        _fields_ = [('cb', ctypes.c_uint), ('flags', ctypes.c_uint)] + [(n, ctypes.c_void_p) for n in
                    ('active', 'focus', 'capture', 'menuowner', 'movesize', 'caret')] + [('rc', ctypes.c_long * 4)]
    g = GTI()
    g.cb = ctypes.sizeof(GTI)
    user32.GetGUIThreadInfo(win32process.GetWindowThreadProcessId(top)[0], ctypes.byref(g))
    return g.focus or top


def settle(secs):
    """wait until the windows stop changing and the app answers messages"""
    if MOTION.get('seconds'):
        film_motion()
    time.sleep(0.25)
    before, end = None, time.time() + secs
    while time.time() < end:
        tops = top_windows()
        if tops == before and all(ask(h, 0, ms=800) is not None for h in tops[:3]):
            break
        before = tops
        time.sleep(0.25)
    still(min(secs, 4))


def film_motion():
    """"record": seconds - keeps what moves after the action (a chart drawing itself, a counter), for the film and the training video"""
    secs, pics, t0 = min(float(MOTION.pop('seconds')), 10), [], time.time()
    while time.time() - t0 < secs:
        t = time.time()
        try:
            pics.append(grab(top_windows()[0])[0])
        except Exception:
            pass                                                           # between one window and the next
        time.sleep(max(0, 0.1 - (time.time() - t)))
    MOTION.update(fps=round(len(pics) / secs, 1), files=['%03d_motion_%02d.jpg' % (MOTION['n'], i) for i in range(len(pics))])
    for im, name in zip(pics, MOTION['files']):
        im.save(os.path.join(S, 'shots', name), quality=92)


def still(secs):
    """wait for animations (counters, fades, charts) to end: a picture taken halfway shows values that never existed"""
    last, end = None, time.time() + secs
    while time.time() < end and top_windows():
        try:
            im = grab(top_windows()[0])[0].convert('L')
        except Exception:
            return                                                         # the window closed
        if last is not None and last.size == im.size:
            changed = sum(ImageChops.difference(im, last).histogram()[12:])
            if changed < 60:                                               # a blinking caret is fine
                return
        last = im
        time.sleep(0.15)


def act_windows(step, n):
    return {'windows': [describe(h) for h in top_windows()]}


def act_tree(step, n):
    top = window(step)
    count, cs = {}, []
    for c in sorted(controls(top, step.get('backend')), key=reading_order):
        i = count[c.cls] = count.get(c.cls, -1) + 1                        # the same "index" a target uses together with "class"
        if step.get('all') or c.name or EDITS.search(c.cls):
            cs.append({'text': c.name[:80], 'class': c.cls, 'index': i, 'id': c.auto_id, 'rect': c.rect, 'enabled': c.enabled})
    return {'window': describe(top), 'total': len(cs), 'controls': cs[:step.get('limit', 150)]}


def act_get_text(step, n):
    return {'text': find(step)[1].text()}


def act_control(step, n):
    """click, set_text, select"""
    top, c = find(step)
    if not c.enabled or not usable(top):
        raise StepError('the control or its window is disabled (is another window open in front?)')
    if step['action'] == 'click':
        guard(step, c.name)
        r = {'before': shot(n, 'before', mark=c.rect)}                     # shows WHAT was clicked
        r['how'] = c.click()
        settle(step.get('settle', 8))
        return after_click(r, n)
    r = {'how': getattr(c, step['action'])(str(step['value']))}
    settle(step.get('settle', 8))
    if step['action'] == 'set_text' and not step.get('secret'):
        r['text'] = c.text()
        if r['text'] != str(step['value']):
            r['warning'] = 'the field now shows %r (mask, limit or validation)' % r['text']
    return {**r, 'shot': shot(n, step['action'], mark=c.rect)}


def act_click_xy(step, n):
    """last resort for owner-drawn screens: x and y as seen in the newest screenshot"""
    top = window(step)
    if not step.get('reason'):
        raise StepError('click_xy needs "reason": what is at that point and in which screenshot you saw it')
    guard(step, step['reason'])
    pt = (ORIGIN[0] + step['x'], ORIGIN[1] + step['y'])
    r = {'before': shot(n, 'before', mark=(pt[0] - 9, pt[1] - 9, pt[0] + 9, pt[1] + 9))}
    h = top
    while True:
        child = win32gui.ChildWindowFromPointEx(h, win32gui.ScreenToClient(h, pt), win32con.CWP_SKIPINVISIBLE)
        if not child or child == h:
            break
        h = child
    r['how'] = 'mouse message to ' + win32gui.GetClassName(h)
    post_click(h, *win32gui.ScreenToClient(h, pt))
    settle(step.get('settle', 8))
    return after_click(r, n)


def act_key(step, n):
    vk = KEYS.get(step['value'].upper())
    if not vk:
        raise StepError('unknown key; use one of ' + ', '.join(KEYS))
    h = focused(window(step))
    win32gui.PostMessage(h, win32con.WM_KEYDOWN, vk, 1)
    win32gui.PostMessage(h, win32con.WM_KEYUP, vk, 1)
    settle(step.get('settle', 8))
    return {'shot': shot(n, 'key')}


def act_type(step, n):
    h = focused(window(step))
    for ch in step['value']:
        win32gui.PostMessage(h, win32con.WM_CHAR, ord(ch), 1)
    settle(step.get('settle', 8))
    return {'shot': shot(n, 'type')}


def act_menu(step, n):
    r = {'how': native_menu(step)}
    settle(step.get('settle', 8))
    return {**r, 'shot': shot(n, 'menu')}


def act_wait_window(step, n):
    end = time.time() + step.get('wait', 30)
    while True:
        try:
            return {'window': describe(window(step)), 'shot': shot(n, 'window')}
        except StepError:
            if time.time() > end:
                raise
            time.sleep(0.3)


def act_wait(step, n):
    time.sleep(min(float(step.get('seconds', 1)), 60))
    return {}


def act_close(step, n):
    win32gui.PostMessage(window(step), win32con.WM_CLOSE, 0, 0)
    settle(step.get('settle', 8))
    return {'shot': shot(n, 'close')}


def act_check(step, n):
    """the verdict: expected x observed, in a control, in a file the app wrote or in what the agent read in the picture"""
    if 'http' in step:
        return act_http(step, n)
    if 'file' in step:
        path = os.path.join(CFG['cwd'], step['file'])
        if not os.path.isfile(path):
            return {'expected': step['text'], 'observed': 'file not found: ' + step['file'], 'ok': False}
        with open(path, 'rb') as f:
            b = f.read()
        try:
            lines = b.decode('utf-8-sig').splitlines()
        except UnicodeDecodeError:
            lines = b.decode('mbcs', 'replace').splitlines()
        hit = [x for x in lines if (re.search(step['text'][3:], x, re.I) if step['text'].startswith('re:') else step['text'].lower() in x.lower())]
        return {'expected': step['text'], 'observed': hit[-1][:300] if hit else 'no such line (%d lines)' % len(lines), 'ok': bool(hit) == step.get('exists', True), 'shot': shot(n, 'check'), **({'expected': 'no line with ' + step['text']} if step.get('exists') is False else {})}
    if 'seen' in step:                                                     # owner-drawn value: the agent looked at the newest picture first
        return {'expected': step['text'], 'observed': step['seen'], 'by_eye': True, 'ok': same(step['text'], str(step['seen'])), 'shot': shot(n, 'check')}
    if 'text' in step:
        c = find(step)[1]
        r = {'expected': step['text'], 'observed': c.text(), 'shot': shot(n, 'check', mark=c.rect)}
        r['ok'] = same(step['text'], r['observed'])
        return r
    want, seen, mark = step.get('exists', True), True, None
    try:
        if step.get('target'):
            mark = find(step)[1].rect
        else:
            window(step)
    except StepError:
        seen = False
    return {'expected': want, 'observed': seen, 'ok': seen == want, 'shot': shot(n, 'check', mark=mark)}


def dig(obj, path):
    """data.items.0.name"""
    for k in path.split('.'):
        obj = obj[int(k)] if isinstance(obj, list) else obj[k]
    return obj


def fill(v):
    """${name} becomes the value that an earlier step saved"""
    if isinstance(v, str):
        whole = re.fullmatch(r'\$\{(\w+)\}', v)
        if whole and whole[1] in VARS:
            return VARS[whole[1]]
        return re.sub(r'\$\{(\w+)\}', lambda m: str(VARS.get(m[1], m[0])), v)
    return {k: fill(x) for k, x in v.items()} if isinstance(v, dict) else [fill(x) for x in v] if isinstance(v, list) else v


def act_http(step, n):
    """one request to the back end; inside a check it compares the status and the fields of the answer"""
    q = step['http']
    url = urllib.parse.urljoin(CFG.get('api') or CFG.get('url') or '', fill(q['url']))
    method = q.get('method', 'POST' if 'json' in q else 'GET').upper()
    local = re.search(r'^(localhost|127\.0\.0\.1|\[?::1\]?|.+\.(localhost|test))$', urllib.parse.urlsplit(url).hostname or '', re.I)
    if not step.get('confirm') and (method == 'DELETE' or method not in ('GET', 'HEAD', 'OPTIONS') and not local):
        raise StepError('%s %s changes data%s. Make sure it is a test environment and a test record, then repeat with "confirm": true' % (method, url, '' if local else ' on a server that is not this PC'))
    body = json.dumps(fill(q['json'])).encode() if 'json' in q else None
    req = urllib.request.Request(url, body, {**({'Content-Type': 'application/json'} if body else {}), **fill(q.get('headers', {}))}, method=method)
    u = urllib.parse.urlsplit(url)
    if u.hostname == 'localhost':                                          # Windows tries IPv6 first and may lose 2 s, which would look like a slow server
        try:
            socket.create_connection(('127.0.0.1', u.port or (443 if u.scheme == 'https' else 80)), 0.5).close()
            req.full_url = url.replace('localhost', '127.0.0.1', 1)
            req.add_header('Host', u.netloc)
        except OSError:
            pass
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=q.get('timeout', 30)) as a:
            status, raw = a.status, a.read()
    except urllib.error.HTTPError as e:                                    # 400, 404, 500... are answers too
        status, raw = e.code, e.read()
    except (OSError, ValueError) as e:
        raise StepError('no answer from %s: %s' % (url, e))
    ms = int((time.time() - t0) * 1000)
    text = raw.decode('utf-8', 'replace')
    try:
        data = json.loads(text)
        text = json.dumps(data, ensure_ascii=False, indent=2)
    except ValueError:
        data = None
    for name, path in step.get('save', {}).items():
        VARS[name] = dig(data, path)
    hide = bool(step.get('secret') or step.get('save'))                    # a saved value is usually a token
    want, seen = {'status': step.get('status', 200)} if step['action'] == 'check' or 'status' in step else {}, {'status': status}
    for path, v in step.get('json', {}).items():
        want[path] = fill(v)
        try:
            seen[path] = dig(data, path)
        except (KeyError, IndexError, TypeError, ValueError):
            seen[path] = 'missing'
    show = lambda d: ', '.join('%s = %s' % (k, json.dumps(v, ensure_ascii=False)) for k, v in d.items())
    name = '%03d_http.png' % n
    path = urllib.parse.urlsplit(url)
    adt_film.terminal('> %s %s%s\n%s\nHTTP %d   %d ms\n\n%s' % (method, path.netloc, path.path, '' if body is None or hide else json.dumps(q['json'], ensure_ascii=False), status, ms,
                                                           '(hidden)' if hide else '\n'.join(text.split('\n')[:14]))).save(os.path.join(S, 'shots', name))
    r = {'status': status, 'ms': ms, 'answer': '(hidden)' if hide else text[:1500], 'shot': name}
    return {**r, 'expected': show(want), 'observed': show(seen), 'ok': want == seen} if want else r


def act_screenshot(step, n):
    return {'shot': shot(n, 'screen', window(step) if step.get('window') else None)}


ACTIONS = {'windows': act_windows, 'tree': act_tree, 'get_text': act_get_text, 'click': act_control, 'set_text': act_control, 'select': act_control,
           'click_xy': act_click_xy, 'key': act_key, 'type': act_type, 'menu': act_menu, 'wait_window': act_wait_window, 'wait': act_wait,
           'close': act_close, 'http': act_http, 'check': act_check, 'screenshot': act_screenshot}


def execute(step, n):
    rec, t0 = {'n': n, 'time': time.strftime('%H:%M:%S'), 'step': {**step, 'value': '***'} if step.get('secret') else step, 'ok': True}, time.time()
    MOTION.clear()
    MOTION.update({'n': n, 'seconds': step['record']} if step.get('record') else {})
    try:
        f = ACTIONS.get(step.get('action'))
        if not f:
            raise StepError('unknown action %r; use one of %s' % (step.get('action'), ', '.join(ACTIONS)))
        rec.update(f({**step, **{k: fill(step[k]) for k in ('value', 'text', 'target', 'url') if k in step}}, n))
        if MOTION.get('files'):
            rec['motion'] = {'files': MOTION['files'], 'fps': MOTION['fps']}
    except Exception as e:
        rec.update(ok=False, error=str(e) if isinstance(e, StepError) else traceback.format_exc()[-900:])
        rec['shot'] = shot(n, 'problem')
    if NOTICES:
        rec['problems'] = list(dict.fromkeys(NOTICES))[:10]
        NOTICES.clear()
    rec['seconds'] = round(time.time() - t0, 1)
    record(rec)
    return rec


def stop_app():
    for h in top_windows():
        win32gui.PostMessage(h, win32con.WM_CLOSE, 0, 0)
    try:
        APP.wait(5)
    except subprocess.TimeoutExpired:
        for p in app_pids():                                               # only what this session started
            adt_proc.kill(p)


class Process:
    """the part of subprocess.Popen that this file uses"""
    def __init__(self, handle, pid):
        self.handle, self.pid = handle, pid

    def poll(self):
        code = win32process.GetExitCodeProcess(self.handle)
        return None if code == 259 else code

    def wait(self, secs):
        end = time.time() + secs
        while self.poll() is None:
            if time.time() > end:
                raise subprocess.TimeoutExpired(CFG['exe'], secs)
            time.sleep(0.1)


def launch():
    args = [x.strip('"') for x in shlex.split(CFG['args'] or '', posix=False)]
    if not CFG.get('aside'):
        return subprocess.Popen([CFG['exe']] + args, cwd=CFG['cwd'])       # inherits this desktop
    si = win32process.STARTUPINFO()
    si.dwFlags, si.wShowWindow = win32con.STARTF_USEPOSITION | win32con.STARTF_USESHOWWINDOW, 4      # 4 = show without taking the focus
    si.dwX, si.dwY = win32api.GetSystemMetrics(76) + win32api.GetSystemMetrics(78) + 200, 60
    h, _, pid, _ = win32process.CreateProcess(CFG['exe'], subprocess.list2cmdline([CFG['exe']] + args), None, None, False, 0, None, CFG['cwd'], si)
    return Process(h, pid)


def main():
    global APP
    log('starting ' + CFG['exe'])
    APP = launch()
    state = {'driver_pid': os.getpid(), 'driver_started': adt_proc.started(os.getpid()), 'app_pid': APP.pid, 'ready': False}
    save(os.path.join(S, 'state.json'), state)
    end = time.time() + 45
    while time.time() < end and not CFG.get('api') and not top_windows() and APP.poll() is None:
        time.sleep(0.3)
    settle(10)
    record({'n': 0, 'time': time.strftime('%H:%M:%S'), 'step': {'action': 'start'}, 'ok': bool(top_windows() or CFG.get('api')), 'shot': shot(0, 'start')})
    state.update(ready=True, windows=[describe(h) for h in top_windows()], blank=bool(top_windows()) and 'url' not in CFG and blank(top_windows()[0]))
    save(os.path.join(S, 'state.json'), state)
    n = done = 0
    while True:
        todo = os.path.join(S, 'cmd', '%04d.json' % (done + 1))
        if not os.path.exists(todo):
            time.sleep(0.1)
            continue
        done += 1
        results, ok, stop = [], True, False
        for step in json.load(open(todo, encoding='utf-8')):
            if step.get('action') == '_stop':
                stop = True
                break
            n += 1
            results.append(execute(step, n))
            if not results[-1]['ok'] and not step.get('optional') and step['action'] != 'check':
                ok = False                                                 # later steps would act on an unexpected screen
                break
        ok = ok and all(r['ok'] for r in results if r['step'].get('action') == 'check')
        if stop:
            stop_app()
        save(os.path.join(S, 'resp', '%04d.json' % done),
             {'ok': ok, 'app_running': APP.poll() is None, 'results': results, 'windows': [] if stop else [describe(h) for h in top_windows()]})
        if stop:
            return


if __name__ == '__main__':
    try:
        main()
    except Exception:
        log(traceback.format_exc())
        raise
