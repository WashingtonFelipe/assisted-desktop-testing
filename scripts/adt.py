"""adt - assisted desktop testing: one command line for the whole workflow.

    python adt.py doctor [--install]
    python adt.py scan    PROJECT
    python adt.py recall  --project PROJECT [--about "word word"]
    python adt.py start   --exe APP.exe [--args "..."] [--cwd DIR] --session DIR [--visible] [--mirror]
    python adt.py start   --url http://localhost:5173 [--size 1280x720] --session DIR [--mirror]      a web page
    python adt.py start   --api http://localhost:5000 --session DIR                                  a back end alone
    python adt.py step    --session DIR --file steps.json     (or the JSON inline)
    python adt.py stop    --session DIR
    python adt.py result  --session DIR                         what passed, what failed and what to do next
    python adt.py retest  --from DIR --session NEW [--exe APP.exe] [--steps steps.json] [--mirror]      the same test again, compared with the round before
    python adt.py suggest --project PROJECT                     what would make it easier to test; changes nothing
    python adt.py allow   --project PROJECT --rule "what the user authorized" --words "what the user wrote" [--revoke]
    python adt.py learn   --project PROJECT --title T --symptom S --cause C --fix F [--scope project|tool] [--replace]
    python adt.py finish  --project PROJECT --session DIR --notes notes.json [--lang en|pt-BR] [--out DIR] [--no-film]
    python adt.py training (--session DIR [--notes notes.json] | --scenes scenes.json) --out DIR [--lang en|pt-BR] [--voice auto|NAME|elevenlabs:ID | --audio DIR] [--count] [--wallpaper current]

Every command prints one JSON object on stdout, so any agent can parse it.
"""
import argparse, importlib.util, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:                           # python -I leaves this folder out
    sys.path.insert(0, HERE)
MODULES = {'pywinauto': 'pywinauto', 'win32gui': 'pywin32', 'PIL': 'Pillow'}


def out(obj, code=0):
    sys.stdout.reconfigure(encoding='utf-8')
    print(json.dumps(obj, ensure_ascii=False, indent=1))
    sys.exit(code)


def read_json(path):
    with open(path, encoding='utf-8-sig') as f:
        return json.load(f)


def write_json(path, obj):
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(path + '.tmp', path)                # the reader never sees a half-written file


def memory_dir(project, scope='project'):
    """project lessons live with the project; tool lessons (any app) live in the user's home, so every project benefits"""
    d = os.path.join(os.path.expanduser('~'), '.assisted-testing') if scope == 'tool' else os.path.join(os.path.abspath(project), '.assisted-testing')
    os.makedirs(d, exist_ok=True)
    return d


def cmd_doctor(a):
    if a.web:
        MODULES['playwright'] = 'playwright'
    missing = [p for m, p in MODULES.items() if not importlib.util.find_spec(m)]
    if missing and a.install:
        subprocess.run([sys.executable, '-m', 'pip', 'install', *missing], stdout=sys.stderr, check=False)
        importlib.invalidate_caches()
        missing = [p for m, p in MODULES.items() if not importlib.util.find_spec(m)]
    ok = sys.platform == 'win32' and not missing and sys.version_info >= (3, 9)
    out({'ok': ok, 'platform': sys.platform, 'python': sys.version.split()[0], 'missing': missing,
         'hint': '' if ok else 'python -I or -s hides packages installed for this user; run without it before installing anything' if missing and sys.flags.no_user_site else 'needs Windows and Python 3.9+; run: python adt.py doctor --install'}, 0 if ok else 1)


def cmd_scan(a):
    import adt_scan
    out(adt_scan.scan(a.project, a.out))


# ---------------------------------------------------------------- memory
def lessons(path):
    if not os.path.exists(path):
        return []
    parts = re.split(r'(?m)^## ', open(path, encoding='utf-8').read())[1:]
    return [{'title': p.split('\n', 1)[0].strip(), 'text': p.split('\n', 1)[1].strip()} for p in parts]


def cmd_recall(a):
    words = [w.lower() for w in re.findall(r'\w{3,}', a.about or '')]
    r = []
    for scope in ('project', 'tool'):
        for x in lessons(os.path.join(memory_dir(a.project, scope), 'KNOWLEDGE.md')):
            hits = sum(w in (x['title'] + x['text']).lower() for w in words)
            if hits or not words:
                r.append({'scope': scope, 'hits': hits, **x})
    r.sort(key=lambda x: -x['hits'])
    h = os.path.join(memory_dir(a.project), 'HISTORY.md')
    past = [x['title'] for x in lessons(h)][-8:]
    allowed = lessons(os.path.join(memory_dir(a.project), 'APPROVALS.md'))
    out({'ok': True, 'standing_approvals': allowed, 'lessons': r[:a.limit], 'total': len(r), 'recent_sessions': past})


def cmd_suggest(a):
    import adt_suggest
    f = os.path.join(memory_dir(a.project), 'project-profile.json')
    if not os.path.exists(f):
        out({'ok': False, 'error': 'run scan first'}, 1)
    done = {x['title'] for x in lessons(os.path.join(memory_dir(a.project), 'APPROVALS.md'))}
    out({'ok': True, 'suggestions': adt_suggest.suggest(os.path.abspath(a.project), read_json(f)), 'already_authorized': sorted(done),
         'next': 'show these to the user and stop. Create nothing until the user chooses'})


def cmd_allow(a):
    """standing permission, written only after the user gave it in the conversation"""
    f = os.path.join(memory_dir(a.project), 'APPROVALS.md')
    keep = [x for x in lessons(f) if x['title'].lower() != a.rule.lower()]
    if not a.revoke:
        if not (a.words or '').strip():
            out({'ok': False, 'error': 'give in --words what the user wrote to authorize this. Without it there is no approval'}, 1)
        keep.append({'title': a.rule, 'text': '- Authorized: %s\n- Words of the user: %s' % (time.strftime('%Y-%m-%d'), a.words)})
    with open(f, 'w', encoding='utf-8') as h:
        h.write('# Standing approvals\n\nWhat the user authorized to be done every time in this project. Anything else needs a new question.\n' + ''.join('\n## %s\n%s\n' % (x['title'], x['text']) for x in keep))
    out({'ok': True, 'file': f, 'approvals': [x['title'] for x in keep]})


def cmd_learn(a):
    f = os.path.join(memory_dir(a.project, a.scope), 'KNOWLEDGE.md')
    old = lessons(f)
    same = [x for x in old if x['title'].lower() == a.title.lower()]
    if same and not a.replace:
        out({'ok': False, 'error': 'this lesson exists; use --replace with the improved text', 'current': same[0]}, 1)
    old = [x for x in old if x not in same]
    old.append({'title': a.title, 'text': '- Updated: %s\n- Symptom: %s\n- Cause: %s\n- What to do: %s' % (time.strftime('%Y-%m-%d'), a.symptom, a.cause, a.fix)})
    with open(f, 'w', encoding='utf-8') as h:
        h.write('# Testing knowledge\n\nRead before testing, improve after. One entry per lesson.\n\n' + '\n\n'.join('## %s\n%s' % (x['title'], x['text']) for x in old) + '\n')
    out({'ok': True, 'file': f, 'lessons': len(old)})


# ---------------------------------------------------------------- session
def alive(session):
    import adt_proc
    try:
        s = read_json(os.path.join(session, 'state.json'))
    except (OSError, ValueError):
        return None
    return s if adt_proc.started(s['driver_pid']) == s['driver_started'] else None      # guards against PID reuse


def cmd_start(a):
    import adt_proc, win32con, win32process, win32service
    session = os.path.abspath(a.session)
    if alive(session):
        out({'ok': False, 'error': 'session already running; send steps to it or stop it first'}, 1)
    if os.path.exists(os.path.join(session, 'steps.jsonl')):
        out({'ok': False, 'error': 'this folder holds evidence of a finished session; use a new folder'}, 1)
    web = a.url or a.api
    if sum(map(bool, (a.exe, a.url, a.api))) != 1:
        out({'ok': False, 'error': 'give one of --exe, --url or --api'}, 1)
    if a.url and not importlib.util.find_spec('playwright'):
        out({'ok': False, 'error': 'playwright is missing', 'hint': 'run: python adt.py doctor --web --install'}, 1)
    if a.exe and not os.path.isfile(a.exe):
        out({'ok': False, 'error': 'executable not found: ' + a.exe}, 1)
    for d in ('cmd', 'resp', 'shots'):
        os.makedirs(os.path.join(session, d), exist_ok=True)
    name = '' if a.visible or a.aside or web else 'adt_%d' % os.getpid()
    exe = web or os.path.abspath(a.exe)
    write_json(os.path.join(session, 'config.json'), {'exe': exe, 'args': a.args, 'cwd': os.path.abspath(a.cwd or (os.getcwd() if web else os.path.dirname(exe))), 'backend': a.backend, **({'aside': True} if a.aside else {}),
                                                     **({'url': a.url, 'size': a.size} if a.url else {'api': a.api} if a.api else {}),
                                                     'desktop': name, 'started': time.strftime('%Y-%m-%d %H:%M')})
    si = win32process.STARTUPINFO()
    si.dwFlags, si.wShowWindow = win32con.STARTF_USESHOWWINDOW, win32con.SW_HIDE
    desk = win32service.CreateDesktop(name, 0, win32con.GENERIC_ALL, None) if name else None      # kept open until the driver is inside
    if name:
        si.lpDesktop = 'WinSta0\\' + name
    line = subprocess.list2cmdline([sys.executable, '-W', 'ignore', os.path.join(HERE, 'adt_web.py' if web else 'adt_driver.py'), session])
    pid = win32process.CreateProcess(None, line, None, None, False, win32con.CREATE_NEW_CONSOLE, None, HERE, si)[2]
    end, st = time.time() + a.timeout, None
    while time.time() < end:
        st = alive(session)
        if st and st.get('ready'):
            break
        if adt_proc.started(pid) is None:
            log = os.path.join(session, 'driver.log')
            out({'ok': False, 'error': 'the driver ended during start', 'log': open(log, encoding='utf-8').read()[-1500:] if os.path.exists(log) else ''}, 1)
        time.sleep(0.3)
    else:
        out({'ok': False, 'error': 'the driver did not become ready', 'session': session}, 1)
    if a.mirror and (desk or web):
        pyw = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
        subprocess.Popen([pyw if os.path.exists(pyw) else sys.executable, os.path.join(HERE, 'adt_mirror.py'), session], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    out({'ok': bool(st.get('windows') or a.api), 'session': session, 'app_pid': st['app_pid'], 'hidden': bool(desk or web), 'windows': st.get('windows', []),
         **({'warning': 'the picture is empty: the graphics card draws this app (common in WPF). Stop, and start again with --aside'} if st.get('blank') else {}),
         **({} if st.get('windows') or a.api else {'error': 'the app opened no window: wrong working directory, missing DLL or it closed by itself'})})


def send(session, steps, timeout):
    if not alive(session):
        return {'ok': False, 'error': 'the session is not running'}
    n = len([x for x in os.listdir(os.path.join(session, 'cmd')) if x.endswith('.json')]) + 1
    write_json(os.path.join(session, 'cmd', '%04d.json' % n), steps)
    resp, end = os.path.join(session, 'resp', '%04d.json' % n), time.time() + timeout
    while time.time() < end:
        if os.path.exists(resp):
            return read_json(resp)
        if not alive(session):
            return {'ok': False, 'error': 'the driver ended; see driver.log'}
        time.sleep(0.1)
    return {'ok': False, 'error': 'timeout: the app may be busy or a modal window may be open'}


def cmd_step(a):
    steps = read_json(a.file) if a.file else json.loads(a.json or '[]')
    r = send(os.path.abspath(a.session), steps if isinstance(steps, list) else [steps], a.timeout)
    out(r, 0 if r.get('ok') else 1)


def cmd_stop(a):
    r = send(os.path.abspath(a.session), [{'action': '_stop'}], a.timeout)
    out(r, 0 if r.get('ok') else 1)


def cmd_result(a):
    import adt_result
    out(adt_result.result(a.session))


def cmd_retest(a):
    """after a fix: the same steps in a new session, then the comparison. The old session stays as evidence"""
    import adt_result
    old, new = os.path.abspath(a.old), os.path.abspath(a.session)
    c = adt_result.config(old)
    steps = read_json(a.steps) if a.steps else adt_result.steps_of(old)
    if not steps:
        out({'ok': False, 'error': 'the session has no steps to repeat: ' + old}, 1)
    if not a.steps and any(x.get('secret') or x.get('value') == '***' for x in steps):
        out({'ok': False, 'error': 'a secret value was not recorded, so it cannot be repeated', 'hint': 'give the steps again with --steps steps.json'}, 1)
    where = ['--url', c['url'], '--size', c['size']] if c.get('url') else ['--api', c['api']] if c.get('api') else ['--exe', a.exe or c['exe'], '--cwd', c['cwd'], '--backend', c['backend']] + (['--args=' + c['args']] if c.get('args') else [])
    run = lambda *x: json.loads(subprocess.run([sys.executable, os.path.abspath(__file__), *x], stdout=subprocess.PIPE).stdout.decode('utf-8'))
    r = run('start', *where, '--session', new, *(['--aside'] if c.get('aside') else []), *(['--visible'] if not c.get('desktop') and not c.get('aside') and not c.get('url') and not c.get('api') else []), *(['--mirror'] if a.mirror else []))
    if not r.get('ok'):
        out(r, 1)
    path = os.path.join(new, 'config.json')
    write_json(path, {**read_json(path), 'retest_of': old})
    try:
        sent = send(new, steps, a.timeout)
    finally:
        send(new, [{'action': '_stop'}], 40)
    if 'results' not in sent:
        out(sent, 1)
    out(adt_result.result(new))


def cmd_finish(a):
    """manual + presentation + film + history entry, so no test ends undocumented"""
    import adt_report
    mem = memory_dir(a.project)
    profile = os.path.join(mem, 'project-profile.json')
    r = adt_report.build(os.path.abspath(a.session), a.notes, a.lang, a.out, profile if os.path.exists(profile) else None, not a.no_film, a.wallpaper)
    h = os.path.join(mem, 'HISTORY.md')
    new = not os.path.exists(h)
    with open(h, 'a', encoding='utf-8') as f:
        f.write(('# Test history\n' if new else '') + '\n## %s - %s\n- Result: %s (%d checks, %d failed)\n- Documents: %s\n- Not tested: %s\n'
                % (time.strftime('%Y-%m-%d %H:%M'), r['title'], r['verdict'], r['checks'], r['failed'], r['manual'], '; '.join(r.pop('not_tested')) or 'not stated'))
    out({**r, 'history': h, 'next': 'record each new lesson with: adt.py learn'})


def cmd_training(a):
    import adt_training as tr
    if a.scenes:
        data = read_json(a.scenes)
        base = os.path.dirname(os.path.abspath(a.scenes))
        for s in data['scenes']:
            s.update({k: os.path.join(base, s[k]) for k in ('image', 'after') if s.get(k)})
        data = {'goal': '', 'closing': [], **data}
    elif a.session:
        data = tr.from_session(os.path.abspath(a.session), a.notes, a.lang)
    else:
        out({'ok': False, 'error': 'give --session or --scenes'}, 1)
    try:
        out(tr.build(data, os.path.abspath(a.out), a.lang, a.wallpaper, a.audio, a.voice, a.count))
    except (ValueError, OSError) as e:
        out({'ok': False, 'error': str(e)}, 1)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest='cmd', required=True)

    def cmd(name, f, *req):
        x = s.add_parser(name)
        x.set_defaults(f=f)
        for r in req:
            x.add_argument('--' + r, required=True)
        return x
    x = cmd('doctor', cmd_doctor); x.add_argument('--install', action='store_true'); x.add_argument('--web', action='store_true', help='also what web pages need')
    x = cmd('scan', cmd_scan); x.add_argument('project'); x.add_argument('--out')
    x = cmd('recall', cmd_recall, 'project'); x.add_argument('--about'); x.add_argument('--limit', type=int, default=12)
    cmd('suggest', cmd_suggest, 'project')
    x = cmd('allow', cmd_allow, 'project', 'rule'); x.add_argument('--words'); x.add_argument('--revoke', action='store_true')
    x = cmd('learn', cmd_learn, 'project', 'title', 'symptom', 'cause', 'fix')
    x.add_argument('--scope', choices=['project', 'tool'], default='project'); x.add_argument('--replace', action='store_true')
    x = cmd('start', cmd_start, 'session'); x.add_argument('--exe'); x.add_argument('--url'); x.add_argument('--api'); x.add_argument('--size', default='1280x720')
    x.add_argument('--args', default=''); x.add_argument('--cwd')
    x.add_argument('--backend', choices=['auto', 'win32', 'uia'], default='auto'); x.add_argument('--timeout', type=int, default=70)
    x.add_argument('--visible', action='store_true', help='run on the normal desktop'); x.add_argument('--aside', action='store_true', help='normal desktop, beyond the edge of the monitors'); x.add_argument('--mirror', action='store_true', help='live view-only window')
    x = cmd('step', cmd_step, 'session'); x.add_argument('json', nargs='?'); x.add_argument('--file'); x.add_argument('--timeout', type=int, default=180)
    cmd('result', cmd_result, 'session')
    x = cmd('retest', cmd_retest, 'session'); x.add_argument('--from', dest='old', required=True, help='the session to repeat'); x.add_argument('--exe', help='when the new build is in another place')
    x.add_argument('--steps', help='other steps than the recorded ones'); x.add_argument('--mirror', action='store_true'); x.add_argument('--timeout', type=int, default=300)
    cmd('stop', cmd_stop, 'session').add_argument('--timeout', type=int, default=40)
    x = cmd('finish', cmd_finish, 'project', 'session', 'notes'); x.add_argument('--lang', default='en'); x.add_argument('--out', help='folder for the documents')
    x.add_argument('--no-film', action='store_true')
    x.add_argument('--wallpaper', help='film background: "current" or a picture; default is a drawn one')
    x = cmd('training', cmd_training, 'out'); x.add_argument('--session'); x.add_argument('--notes'); x.add_argument('--scenes'); x.add_argument('--lang', default='en')
    x.add_argument('--audio', help='folder with one voice file per scene'); x.add_argument('--voice', help='auto, the name of a Windows voice, or elevenlabs:VOICE_ID[:MODEL] with the key in ELEVEN_KEY; without it, captions only'); x.add_argument('--count', action='store_true', help='only counts the characters of the voice'); x.add_argument('--wallpaper')
    a = p.parse_args()
    try:
        a.f(a)
    except ImportError as e:
        out({'ok': False, 'error': str(e), 'hint': 'run: python adt.py doctor --install'}, 1)


if __name__ == '__main__':
    main()
