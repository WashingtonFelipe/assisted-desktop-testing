"""The same steps, evidence and documents as adt_driver.py, for a web page (--url) or for a back end alone (--api).

The browser is the Edge or Chrome of this PC, without a window and with an empty profile: no cookie or login of the user is used.
"""
import io, os, time, urllib.parse
import adt_driver as D
from PIL import Image, ImageDraw
from adt_film import font

BAR = 44                                             # height of the address bar drawn above the page, so the reader knows where the test is
ANSWER = []                                          # what the step wants to do with alert/confirm/prompt
P = None                                             # playwright
JS = """() => {
  const ROLE = {A: 'link', BUTTON: 'button', SELECT: 'combobox', TEXTAREA: 'textbox', LABEL: 'label', SUMMARY: 'button', IMG: 'image'};
  const clean = s => (s || '').replace(/\\s+/g, ' ').trim();
  const role = e => e.getAttribute('role') || (e.tagName === 'INPUT' ? ({checkbox: 'checkbox', radio: 'radio', button: 'button', submit: 'button', reset: 'button', file: 'file'}[e.type] || 'textbox')
                    : e.isContentEditable ? 'textbox' : ROLE[e.tagName]);
  const name = (e, r) => clean(e.getAttribute('aria-label') || (e.getAttribute('aria-labelledby') || '').split(' ').map(i => document.getElementById(i)?.innerText || '').join(' ')
                    || (e.labels && e.labels.length ? e.labels[0].innerText : '') || (r === 'button' && e.tagName === 'INPUT' ? e.value : '')
                    || (['textbox', 'combobox', 'file'].includes(r) ? e.placeholder || e.name : e.innerText) || e.title || e.alt || '');
  const r = window.__adt = [], out = [];
  const walk = (root, inside) => { for (const e of root.children || []) {
    const b = e.getBoundingClientRect(), s = getComputedStyle(e);
    if (s.display === 'none') continue;
    const seen = b.width > 0 && b.height > 0 && s.visibility !== 'hidden' && s.opacity !== '0';
    let k = role(e), act = k && k !== 'label' && k !== 'image';
    if (!k && !inside && (e.onclick || s.cursor === 'pointer') && !e.querySelector('input,button,a,select,textarea')) { k = 'clickable'; act = true; }
    if (!k && !inside && [...e.childNodes].some(c => c.nodeType === 3 && clean(c.data))) k = 'text';
    if (k && seen && !(inside && !act)) { r.push(e); out.push({cls: k, name: name(e, k).slice(0, 300), id: e.id || e.getAttribute('data-testid') || '', rect: [b.left, b.top, b.right, b.bottom],
      enabled: !e.disabled && e.getAttribute('aria-disabled') !== 'true'}); }
    walk(e, inside || (act && !['list', 'table', 'grid', 'dialog', 'navigation', 'main', 'form', 'group', 'region'].includes(k)));
    if (e.shadowRoot) walk(e.shadowRoot, inside); } };
  walk(document.body || document.documentElement, false);
  return out; }"""


class WebControl:
    def __init__(self, frame, i, d, dx, dy):
        self.frame, self.i, self.cls, self.name, self.auto_id, self.enabled = frame, i, d['cls'], d['name'], d['id'], d['enabled']
        l, t, r, b = d['rect']
        self.rect = tuple(int(v) for v in (l + dx, t + dy + BAR, r + dx, b + dy + BAR))

    def handle(self):
        return self.frame.evaluate_handle('i => window.__adt[i]', self.i).as_element()

    def reveal(self):
        h = self.handle()
        h.scroll_into_view_if_needed(timeout=3000)
        b = h.bounding_box()
        if b:
            self.rect = tuple(int(v) for v in (b['x'], b['y'] + BAR, b['x'] + b['width'], b['y'] + b['height'] + BAR))

    def text(self):
        return self.handle().evaluate("e => e.type === 'checkbox' || e.type === 'radio' ? (e.checked ? 'checked' : 'unchecked') : e.tagName === 'SELECT' ? (e.selectedOptions[0]?.text || '')"
                                      " : 'value' in e && e.tagName !== 'BUTTON' && e.tagName !== 'LI' ? e.value : e.innerText").strip()

    def click(self):
        try:
            self.handle().click(timeout=5000)
        except Exception as e:
            raise D.StepError('the page did not accept the click (something in front of it?): ' + str(e).split('\n')[0][:200])
        return 'browser click'

    def set_text(self, v):
        self.handle().fill(v, timeout=5000)
        self.handle().evaluate('e => e.blur()')
        return 'browser fill'

    def select(self, v):
        try:
            self.handle().select_option(label=v, timeout=5000)
        except Exception:
            raise D.StepError('item %r not found; if the list is not a native one, click it and then click the item' % v)
        return 'browser select'


def controls(top, backend=None):
    r = []
    for f in top.frames:
        dx = dy = 0
        try:
            if f.parent_frame:
                b = f.frame_element().bounding_box()
                if not b:
                    continue
                dx, dy = b['x'], b['y']
            r += [WebControl(f, i, d, dx, dy) for i, d in enumerate(f.evaluate(JS))]
        except Exception:
            continue                                                       # the frame is loading or closed
    return r


def pages():
    return [p for p in reversed(BROWSER.pages) if not p.is_closed()] if BROWSER else []


def address(url):
    u = urllib.parse.urlsplit(url)
    return (u.netloc + u.path) or url                                      # without the query, which may carry a token


def title(p):
    try:
        return p.title()
    except Exception:
        return ''


def window(step):
    ps, w = pages(), step.get('window')
    if not ps:
        raise D.StepError('no page is open')
    for p in ps if w else ps[:1]:
        if not w or D.same(w, title(p)) or D.same(w, p.url) or D.same(w, urllib.parse.urlsplit(p.url).path):
            return p
    raise D.StepError('page %r not found; open pages: %s' % (w, [(title(p), address(p.url)) for p in ps]))


def grab(p):
    im = Image.open(io.BytesIO(p.screenshot(timeout=15000))).convert('RGB')
    out = Image.new('RGB', (im.width, im.height + BAR), (241, 243, 246))
    d = ImageDraw.Draw(out)
    for i, c in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))):
        d.ellipse((16 + i * 20, 16, 28 + i * 20, 28), fill=c)
    d.rounded_rectangle((90, 8, im.width - 16, 36), 14, fill='white', outline=(214, 219, 226))
    d.text((106, 22), address(p.url)[:(im.width - 140) // 7], font=font(14), fill=(60, 68, 80), anchor='lm')
    out.paste(im, (0, BAR))
    return out, (0, 0)


def find(step):
    top, c = desktop_find(step)
    c.reveal()
    return top, c


def settle(secs):
    p = pages()
    if p:
        if D.MOTION.get('seconds'):
            D.film_motion()
        try:
            p[0].wait_for_load_state('networkidle', timeout=secs * 1000)
        except Exception:
            pass                                                           # some pages never stop talking to the server
        p[0].wait_for_timeout(150)
        D.still(min(secs, 4))


def act_goto(step, n):
    pages()[0].goto(urllib.parse.urljoin(pages()[0].url, step['url']), timeout=45000)
    settle(step.get('settle', 8))
    return {'shot': D.shot(n, 'goto')}


def act_click_xy(step, n):
    if not step.get('reason'):
        raise D.StepError('click_xy needs "reason": what is at that point and in which screenshot you saw it')
    D.guard(step, step['reason'])
    x, y = step['x'], step['y']
    r = {'before': D.shot(n, 'before', mark=(x - 9, y - 9, x + 9, y + 9)), 'how': 'browser mouse'}
    window(step).mouse.click(x, y - BAR)
    settle(step.get('settle', 8))
    return D.after_click(r, n)


def act_key(step, n):
    names = {'ESC': 'Escape', 'PGUP': 'PageUp', 'PGDN': 'PageDown', 'UP': 'ArrowUp', 'DOWN': 'ArrowDown', 'LEFT': 'ArrowLeft', 'RIGHT': 'ArrowRight', 'SPACE': 'Space'}
    v = step['value'].upper()
    if v not in D.KEYS:
        raise D.StepError('unknown key; use one of ' + ', '.join(D.KEYS))
    window(step).keyboard.press(names.get(v, v.capitalize()))
    settle(step.get('settle', 8))
    return {'shot': D.shot(n, 'key')}


def act_type(step, n):
    window(step).keyboard.type(step['value'])
    settle(step.get('settle', 8))
    return {'shot': D.shot(n, 'type')}


def act_upload(step, n):
    find(step)[1].handle().set_input_files(os.path.join(D.CFG['cwd'], step['value']))
    settle(step.get('settle', 8))
    return {'shot': D.shot(n, 'upload')}


def act_close(step, n):
    window(step).close()
    return {'shot': D.shot(n, 'close')}


def watch(page):
    """what a person does not see on the page: script errors and failed requests"""
    note = D.NOTICES.append
    page.on('pageerror', lambda e: note('script error: ' + str(e).split('\n')[0][:200]))
    page.on('console', lambda m: note('console: ' + m.text[:200]) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    page.on('response', lambda r: note('%d %s %s' % (r.status, r.request.method, address(r.url))) if r.status >= 400 and not r.url.endswith('favicon.ico') else None)
    page.on('requestfailed', lambda r: note('no answer: %s %s' % (r.method, address(r.url))) if r.failure != 'net::ERR_ABORTED' else None)

    def dialog(d):
        note('%s: %s' % (d.type, d.message[:200]))
        d.accept() if ANSWER and ANSWER[0] == 'accept' or d.type == 'alert' else d.dismiss()
    page.on('dialog', dialog)


class App:
    pid = os.getpid()

    @staticmethod
    def poll():
        return None if D.CFG.get('api') or pages() else 0


def launch():
    global P, BROWSER
    if D.CFG.get('api'):
        return App
    from playwright.sync_api import sync_playwright
    P = sync_playwright().start()
    b, why = None, []
    for channel in ('msedge', 'chrome', None):
        try:
            b = P.chromium.launch(channel=channel, headless=True)
            break
        except Exception as e:
            why.append(str(e).split('\n')[0])
    if not b:
        raise RuntimeError('no browser: install Edge or Chrome, or run "python -m playwright install chromium". ' + ' | '.join(why))
    w, h = map(int, D.CFG['size'].lower().split('x'))
    host = urllib.parse.urlsplit(D.CFG['url']).hostname or ''
    BROWSER = b.new_context(viewport={'width': w, 'height': h}, is_mobile=w < 600, has_touch=w < 600, ignore_https_errors=host in ('localhost', '127.0.0.1'))
    BROWSER.on('page', watch)
    BROWSER.new_page().goto(D.CFG['url'], timeout=45000)
    return App


def stop_app():
    if BROWSER:
        BROWSER.browser.close()
        P.stop()


def execute(step, n):
    ANSWER[:] = [step.get('dialog')]
    return desktop_execute(step, n)


BROWSER, desktop_find, desktop_execute = None, D.find, D.execute
D.controls, D.window, D.grab, D.find, D.settle, D.launch, D.stop_app, D.execute, D.top_windows = controls, window, grab, find, settle, launch, stop_app, execute, pages
D.usable = lambda top: True
D.text_of = title
D.describe = lambda p: {'title': title(p), 'class': address(p.url), 'enabled': True}
D.ACTIONS.pop('menu')
D.ACTIONS.update(goto=act_goto, click_xy=act_click_xy, key=act_key, type=act_type, upload=act_upload, close=act_close)

if __name__ == '__main__':
    try:
        D.main()
    except Exception:
        D.log(D.traceback.format_exc())
        raise
