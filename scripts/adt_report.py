"""Builds the two documents of a session: a MANUAL (to follow step by step) and a PRESENTATION (to show to people), in HTML and PDF."""
import base64, html, io, json, os, shutil, subprocess, tempfile
from PIL import Image
import adt_film, adt_result

T = {'en': dict(manual='MANUAL', deck='PRESENTATION', contents='Contents', summary='Summary', how='How this project is built', tech='How the test was done', steps='Step by step',
                checks='Checks', findings='What was found', changed='Changes made', learned='What was learned', limits='What was not tested', result='Result', expected='Expected',
                observed='Observed', step='Step', passed='PASSED', failed='FAILED', noverdict='NO VERDICT', stopped='Stopped', film='The test running', none='No check was recorded: this document shows actions, not a verdict.',
                rounds='Rounds until it passed', round='Round', fails='What failed', clean='Nothing', app='Application', when='Date', steps_n='steps', checks_n='checks passed', target='The red frame marks the control used.', eye=' (read in the picture)', shown='on screen', hidden='not on screen', of='of',
                prof=dict(lang='Languages', ui='Interface', arch='Architecture', code='Code beside the screens', enc='File encoding', read='Read before changing', build='Build')),
     'pt-BR': dict(manual='MANUAL', deck='APRESENTAÇÃO', contents='Conteúdo', summary='Resumo', how='Como este projeto é feito', tech='Como o teste foi feito', steps='Passo a passo',
                   checks='Conferências', findings='O que foi encontrado', changed='Alterações feitas', learned='O que foi aprendido', limits='O que não foi testado', result='Resultado',
                   expected='Esperado', observed='Obtido', step='Passo', passed='APROVADO', failed='REPROVADO', noverdict='SEM VEREDITO', stopped='Parou', film='O teste rodando',
                   none='Nenhuma conferência foi registrada: este documento mostra ações, não um veredito.', rounds='As rodadas até dar certo', round='Rodada', fails='O que falhou', clean='Nada', app='Aplicação', when='Data', steps_n='passos', checks_n='conferências aprovadas',
                   target='O quadro vermelho marca o controle usado.', eye=' (lido na imagem)', shown='aparece na tela', hidden='não aparece na tela', of='de',
                   prof=dict(lang='Linguagens', ui='Interface', arch='Arquitetura', code='Código junto das telas', enc='Codificação dos arquivos', read='Ler antes de alterar', build='Compilação'))}
BASE = '''*{box-sizing:border-box}body{margin:0;font-family:Inter,"Segoe UI",system-ui,sans-serif;color:#16202e;background:#f3f4fa;-webkit-print-color-adjust:exact;print-color-adjust:exact}
h1,h2,h3,p{margin:0}h1,h2{text-wrap:balance;letter-spacing:-.01em}img{display:block;max-width:100%}code,pre{font-family:Consolas,monospace}
.card{background:#fff;border:1px solid #e3e6f0;border-radius:10px}.chip{display:inline-block;border-radius:6px;padding:.25em .7em;font-weight:700;white-space:nowrap}
.ok{background:#dcfce7;color:#14643a}.bad{background:#fee2e2;color:#9b1c1c}.na{background:#dbeafe;color:#1e40af}pre{background:#0f1724;color:#e6ebf5;border-radius:8px;overflow:auto;white-space:pre-wrap}
table{border-collapse:collapse;width:100%}th,td{text-align:left;vertical-align:top;border-bottom:1px solid #e3e6f0}th{color:#56637a;font-weight:600}'''
MANUAL = BASE + '''body{font-size:16px;line-height:1.6}header{background:#0e2a5c;color:#fff;padding:56px 0 44px}.w{max-width:940px;margin:auto;padding:0 28px}header .k{color:#fbbf24;font-weight:700;font-size:13px;letter-spacing:.08em}
h1{font-size:38px;line-height:1.15;margin:10px 0}header p{color:#cbd8f0;max-width:62ch}.meta{display:flex;flex-wrap:wrap;gap:8px 30px;margin-top:24px;font-size:14px;color:#cbd8f0}.meta b{color:#fff}
main{padding-bottom:70px}h2{font-size:24px;margin:52px 0 14px;display:flex;gap:14px;align-items:center}h2 i{font-style:normal;background:#fbbf24;color:#0e2a5c;border-radius:8px;min-width:38px;height:38px;display:grid;place-items:center;font-size:18px}
h3{font-size:17px}.card{padding:18px 20px;margin:14px 0}.card p,.p{margin:6px 0}pre{padding:12px 14px;font-size:13px;line-height:1.5;margin:10px 0 0}th,td{padding:10px 14px}th{font-size:13px}ul{padding-left:20px;margin:8px 0}li{margin:5px 0}
nav{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:4px 24px;margin-top:26px}nav a{color:#174a8c;text-decoration:none;padding:6px 0;border-bottom:1px solid #dfe3ee}nav a:hover{color:#0e2a5c;border-color:#fbbf24}
.st{display:flex;gap:12px;align-items:baseline}.st b{color:#56637a;font-variant-numeric:tabular-nums}.st .chip{margin-left:auto;font-size:12px}.card img{border:1px solid #d5dae6;border-radius:6px;margin-top:12px}.hint{font-size:13px;color:#56637a;margin-top:18px}
@page{size:A4;margin:14mm 12mm}@media print{body{background:#fff;font-size:13px}.w{max-width:none;padding:0 6mm}header{padding:30px 0}.card,tr{break-inside:avoid}h2{break-after:avoid;margin-top:30px}nav{grid-template-columns:1fr 1fr}.card img{max-height:150mm;width:auto}}'''
DECK = BASE + '''html{scroll-snap-type:y mandatory}body{background:#0a1d42}section{position:relative;width:min(100vw,177.78vh);aspect-ratio:16/9;margin:auto;background:#f3f4fa;scroll-snap-align:center;overflow:hidden;container-type:inline-size;display:flex;flex-direction:column}
section>*{font-size:1.5cqw;line-height:1.45}.top{background:#0e2a5c;color:#fff;display:flex;gap:1.5cqw;align-items:center;padding:1.7cqw 3.7cqw;flex:none}.top i{font-style:normal;font-weight:800;font-size:1.9cqw;background:#fbbf24;color:#0e2a5c;border-radius:.8cqw;min-width:4cqw;height:4cqw;display:grid;place-items:center}
.top h2{font-size:2.4cqw;line-height:1.2}.top small{display:block;font-size:1.05cqw;font-weight:700;letter-spacing:.06em;color:#fbbf24}.in{flex:1;min-height:0;padding:2cqw 3.7cqw 1cqw;display:flex;flex-direction:column;gap:1.3cqw}.foot{flex:none;display:flex;justify-content:space-between;padding:.6cqw 3.7cqw 1.4cqw;font-size:1.05cqw;color:#5b6880}
.cover{background:#0e2a5c;color:#fff;justify-content:center;padding:0 5.6cqw}.cover::before{content:"";position:absolute;width:50cqw;height:50cqw;border-radius:50%;background:#17397a;right:-11cqw;top:-14cqw}.cover>*{position:relative;max-width:56cqw}.cover .k{color:#fbbf24;font-weight:700;font-size:1.2cqw;letter-spacing:.08em}
.cover h1{font-size:4.4cqw;line-height:1.08;margin:1cqw 0 1.6cqw}.cover p{font-size:1.65cqw;color:#cbd8f0}.cover .big{position:absolute;right:6cqw;top:10cqw;text-align:center;max-width:none}.cover .big b{display:block;font-size:9cqw;line-height:1;color:#fbbf24;font-weight:800}.cover .big span{font-size:1.7cqw;color:#8fc0ff;font-weight:700}
.cover .meta{margin-top:5cqw;font-size:1.1cqw;color:#9fb3d9}.g{display:grid;gap:1.1cqw;grid-template-columns:1fr 1fr}.g.three{grid-template-columns:repeat(3,1fr)}.g .card{padding:1.3cqw 1.6cqw}.g .card h3{font-size:1.55cqw;margin-bottom:.3cqw}.g .card p{font-size:1.3cqw;color:#3b485c}.g pre{font-size:1.1cqw;padding:.8cqw 1cqw;margin:.7cqw 0 0}
.shot{flex:1;min-height:0;display:flex;justify-content:center;align-items:center}.shot img{max-height:100%;max-width:100%;object-fit:contain;border-radius:.6cqw;border:1px solid #cfd5e3}section table{background:#fff;border-radius:10px}section td,section th{padding:.75cqw 1.3cqw;font-size:1.3cqw}ul{margin:0;padding:0;list-style:none;display:grid;gap:1cqw}ul.card{padding:1.6cqw 2cqw}li{font-size:1.5cqw;padding-left:1.8cqw;position:relative}li::before{content:"";position:absolute;left:0;top:.65cqw;width:.8cqw;height:.8cqw;border-radius:.2cqw;background:#fbbf24}
.lead{font-size:1.6cqw;color:#3b485c;max-width:80cqw}@page{size:1280px 720px;margin:0}@media print{html{scroll-snap-type:none}body{background:#fff}section{width:1280px;height:720px;break-after:page;break-inside:avoid}}'''
NAV = '''<script>addEventListener('keydown',e=>{const s=[...document.querySelectorAll('section')],h=innerHeight/2,i=s.findIndex(x=>{const r=x.getBoundingClientRect();return r.top<=h&&r.bottom>h});
const d={ArrowRight:1,ArrowDown:1,PageDown:1,' ':1,ArrowLeft:-1,ArrowUp:-1,PageUp:-1}[e.key];if(d){e.preventDefault();const t=s[Math.min(Math.max(i+d,0),s.length-1)];t.scrollIntoView({block:'center'})}})</script>'''
esc = lambda s: html.escape(str(s))


def picture(path, limit):
    im = Image.open(path).convert('RGB')
    im.thumbnail((limit, 4000), Image.LANCZOS)
    b = io.BytesIO()
    im.quantize(200, dither=Image.Dither.NONE).save(b, 'PNG', optimize=True)
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()


def data_uri(path, mime):
    with open(path, 'rb') as f:
        return 'data:%s;base64,%s' % (mime, base64.b64encode(f.read()).decode())


def as_items(v):
    """notes accept a text, a list of texts or a list of {title, text, code}"""
    if not v:
        return []
    return [{'text': x} if isinstance(x, str) else x for x in ([v] if isinstance(v, (str, dict)) else v)]


def card(x):
    parts = ['<h3>%s</h3>' % esc(x['title'])] if x.get('title') else []
    parts += ['<p>%s</p>' % esc(p) for p in str(x.get('text', '')).split('\n') if p.strip()]
    if x.get('code'):
        parts.append('<pre>%s</pre>' % esc(x['code']))
    if x.get('image'):
        parts.append('<img alt="%s" src="%s">' % (esc(x.get('title', '')), picture(x['image'], 1200)))
    return '<div class="card">%s</div>' % ''.join(parts)


def share(items, most):
    """splits a list over slides in equal parts, so no slide is left with one lonely item"""
    n = -(-len(items) // most)
    return [items[len(items) * i // n:len(items) * (i + 1) // n] for i in range(n)]


def rich(v):
    items = as_items(v)
    if any(x.get('title') or x.get('code') for x in items):
        return ''.join(map(card, items))
    return '<p class="p">%s</p>' % esc(items[0]['text']) if len(items) == 1 else '<ul>%s</ul>' % ''.join('<li>%s</li>' % esc(x['text']) for x in items)


def values(r, t):
    f = lambda v: (t['shown'] if v else t['hidden']) if isinstance(v, bool) else v
    return f(r.get('expected', '')), '%s%s' % (f(r.get('observed', r.get('error', ''))), t['eye'] if r.get('by_eye') else '')


def profile_rows(path, N, t):
    if not path:
        return []
    with open(path, encoding='utf-8-sig') as f:
        P = json.load(f)
    a, c = P['architecture'], P['conventions']
    rows = dict(lang=', '.join('%s (%d)' % x for x in P['languages'].items()), ui=', '.join(P['frameworks']) or '-', arch=a['reading'], code='%d%%' % a['code_beside_forms_percent'],
                enc=', '.join('%s: %d' % x for x in c['encoding'].items()), read=', '.join(c['read_first']) or '-', build=P['build'][0] if P['build'] else '-')
    return [(t['prof'][k], N.get('profile_text', {}).get(k, v)) for k, v in rows.items()]


def pdf(page, dest):
    """prints with the Edge or Chrome already installed; returns None when there is none"""
    exe = next((p for p in [shutil.which('msedge'), shutil.which('chrome')] + [os.path.join(os.environ.get(v, ''), s) for v in ('ProgramFiles(x86)', 'ProgramFiles', 'LocalAppData')
                for s in (r'Microsoft\Edge\Application\msedge.exe', r'Google\Chrome\Application\chrome.exe')] if p and os.path.isfile(p)), None)
    if not exe:
        return None
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        subprocess.run([exe, '--headless=new', '--disable-gpu', '--no-first-run', '--user-data-dir=' + d, '--no-pdf-header-footer', '--virtual-time-budget=8000',
                        '--print-to-pdf=' + dest, 'file:///' + page.replace('\\', '/').replace(' ', '%20')], capture_output=True, timeout=180)
    return dest if os.path.exists(dest) else None


def build(session, notes, lang='en', out=None, profile=None, film=True, wallpaper=None):
    t = T.get(lang, T['en'])
    with open(notes, encoding='utf-8-sig') as f:
        N = json.load(f)
    with open(os.path.join(session, 'config.json'), encoding='utf-8') as f:
        cfg = json.load(f)
    out = os.path.abspath(out or os.path.join(session, 'documents'))
    os.makedirs(out, exist_ok=True)
    recs = adt_film.records(session)
    label = lambda r: adt_film.name(r['step'], adt_film.TXT.get(lang, adt_film.TXT['en']))
    shot = lambda n: os.path.join(session, 'shots', n)
    checks = [r for r in recs if r['step']['action'] == 'check']
    bad = [r for r in checks if not r['ok']]
    verdict, style = (t['failed'], 'bad') if bad else (t['passed'], 'ok') if checks else (t['noverdict'], 'na')
    title, app = N['title'], N.get('app') or os.path.basename(cfg['exe'].rstrip('/'))
    movie = adt_film.build(session, os.path.join(out, 'film'), lang, wallpaper) if film else {}
    still = data_uri(movie['still'], 'image/png') if movie else ''
    gif = '<img alt="%s" src="%s">' % (esc(t['film']), '@FILM@') if movie else ''
    prof = profile_rows(profile, N, t)
    table = '<table><tr><th>%s</th><th>%s</th><th>%s</th><th>%s</th></tr>%s</table>'
    row = lambda r: '<tr><td>%s</td><td>%s</td><td>%s</td><td><span class="chip %s">%s</span></td></tr>' % (
        esc(label(r)), *map(esc, values(r, t)), 'ok' if r['ok'] else 'bad', t['passed'] if r['ok'] else t['failed'])
    head = (t['checks'], t['expected'], t['observed'], t['result'])

    chain = [(s, adt_result.config(s)['started'], list(adt_result.outcome(s).values())) for s in adt_result.rounds(session)]
    story = table % (t['round'], t['when'], t['fails'], t['result'], ''.join('<tr><td>%d</td><td>%s</td><td>%s</td><td><span class="chip %s">%s</span></td></tr>' % (
        i, esc(when), '<br>'.join(esc(x['title']) for x in v if not x['ok']) or t['clean'], *(('ok', t['passed']) if all(x['ok'] for x in v) else ('bad', t['failed']))) for i, (_, when, v) in enumerate(chain, 1))) if len(chain) > 1 else ''

    # ---- manual
    S = []
    add = lambda key, body: S.append((t[key], body)) if body else None
    add('summary', rich(N['summary']) if N.get('summary') else '')
    add('film', '<div class="card">%s</div>' % gif if gif else '')
    add('how', (rich(N['project']) if N.get('project') else '') + ('<table class="card">%s</table>' % ''.join('<tr><th>%s</th><td>%s</td></tr>' % (esc(a), esc(b)) for a, b in prof) if prof else ''))
    add('tech', rich(N['technical']) if N.get('technical') else '')
    steps = ''
    for i, r in enumerate(recs):
        nxt = recs[i + 1]['step']['action'] if i + 1 < len(recs) else ''
        pic = r.get('before') or ('' if r['step']['action'] == nxt == 'set_text' and r['ok'] else r.get('shot'))      # a form being filled needs one picture, not five
        pics = [p for p in (pic, r.get('shot') if r.get('before') and not nxt else '') if p and os.path.exists(shot(p))]
        steps += '<div class="card"><div class="st"><b>%d</b><h3>%s</h3>%s</div>%s%s</div>' % (
            i + 1, esc(label(r)), '' if r['ok'] and r not in checks else '<span class="chip %s">%s</span>' % (('ok', t['passed']) if r['ok'] else ('bad', t['failed'] if r in checks else t['stopped'])),
            '' if r['ok'] or r in checks else '<p>%s</p>' % esc(r.get('error', '')), ''.join('<p class="hint">%s</p>' % esc(x) for x in r.get('problems', [])) + ''.join('<img loading="lazy" alt="%s" src="%s">' % (esc(label(r)), picture(shot(p), 1200)) for p in pics))
    add('steps', '<p class="hint">%s</p>' % t['target'] + steps)
    add('checks', '<div class="card" style="padding:0">%s</div>' % (table % (*head, ''.join(map(row, checks)))) if checks else '<p class="p">%s</p>' % t['none'])
    add('rounds', '<div class="card" style="padding:0">%s</div>' % story if story else '')
    for x in N.get('sections', []):                                          # extra subjects, for example how to use the tool
        S.append((x['title'], rich(x['items'])))
    for key, field in (('findings', 'findings'), ('changed', 'changes'), ('learned', 'learned'), ('limits', 'not_tested')):
        add(key, rich(N[field]) if N.get(field) else '')
    doc = lambda css, body: '<!DOCTYPE html><html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%s</title><style>%s</style></head><body>%s</body></html>' % (lang, esc(title), css, body)
    manual = doc(MANUAL, '<header><div class="w"><div class="k">%s</div><h1>%s</h1><p>%s</p><div class="meta"><span>%s <b>%s</b></span><span>%s <b>%s</b></span><span>%s <span class="chip %s">%s</span></span></div></div></header><main class="w"><nav aria-label="%s">%s</nav>%s</main>' % (
        t['manual'], esc(title), esc(N.get('goal', '')), t['app'], esc(app), t['when'], cfg['started'], t['result'], style, verdict, t['contents'],
        ''.join('<a href="#s%d">%d. %s</a>' % (i, i, esc(a)) for i, (a, _) in enumerate(S, 1)), ''.join('<h2 id="s%d"><i>%d</i>%s</h2>%s' % (i, i, esc(a), b) for i, (a, b) in enumerate(S, 1))))

    # ---- presentation
    D = []
    slide = lambda kicker, head_, body: D.append((kicker, head_, body))
    cards = lambda v, n=6: '<div class="g%s">%s</div>' % (' three' if len(v) > 4 else '', ''.join(map(card, v[:n])))

    def section(key, v, head_=None):
        items = as_items(v)
        for part in share(items, 2 if any(x.get('image') or str(x.get('code') or '').count('\n') > 6 for x in items) else 4 if any(x.get('title') for x in items) else 8):
            slide(t['deck'], head_ or t[key], cards(part) if any(x.get('title') for x in part) else '<ul class="card">%s</ul>' % ''.join('<li>%s</li>' % esc(x['text']) for x in part))
    if gif:
        slide(app, t['film'], '<div class="shot">%s</div>' % gif)
    if prof:
        slide(t['deck'], t['how'], ('<p class="lead">%s</p>' % esc(as_items(N['project'])[0]['text']) if N.get('project') else '') + cards([{'title': a, 'text': b} for a, b in prof]))
    section('tech', N.get('technical'))
    show = [r for r in recs if r['step'].get('slide')] or [r for r in recs if r['step']['action'] in ('click', 'click_xy', 'menu', 'check')][:10]
    for k, r in enumerate(show, 1):
        p = r.get('shot') if r in checks or not r.get('before') or r['step'].get('slide') == 'after' else r['before']
        if p and os.path.exists(shot(p)):
            slide('%s %d %s %d' % (t['step'], k, t['of'], len(show)), label(r), '<div class="shot"><img alt="%s" src="%s"></div>' % (esc(label(r)), picture(shot(p), 1400)))
    for part in share(checks, 7):
        slide(t['result'], t['checks'], table % (*head, ''.join(map(row, part))))
    if story:
        slide(t['result'], t['rounds'], story)
    for x in N.get('sections', []):
        section(None, x['items'], x['title'])
    for key, field in (('findings', 'findings'), ('changed', 'changes'), ('learned', 'learned'), ('limits', 'not_tested')):
        section(key, N.get(field))
    cover = '<section class="cover"><div class="k">%s</div><h1>%s</h1><p>%s</p><div class="big"><b>%s</b><span>%s</span></div><div class="meta">%s · %s</div></section>' % (
        t['deck'], esc(title), esc(N.get('goal', '')), '%d/%d' % (len(checks) - len(bad), len(checks)) if checks else len(recs), t['checks_n'] if checks else t['steps_n'], esc(app), cfg['started'])
    deck = doc(DECK, cover + ''.join('<section><div class="top"><i>%d</i><div><small>%s</small><h2>%s</h2></div></div><div class="in">%s</div><div class="foot"><span>%s</span><span>%d %s %d</span></div></section>' % (
        i, esc(a), esc(b), c, esc(title), i + 1, t['of'], len(D) + 1) for i, (a, b, c) in enumerate(D, 1)) + NAV)
    r = {'ok': True, 'title': title, 'verdict': verdict, 'checks': len(checks), 'failed': len(bad), 'stopped_steps': sum(not x['ok'] and x not in bad for x in recs), 'not_tested': [x['text'] for x in as_items(N.get('not_tested'))]}
    for key, body in (('manual', manual), ('presentation', deck)):
        r[key] = os.path.join(out, key + '.html')
        with open(r[key], 'w', encoding='utf-8') as f:
            f.write(body.replace('@FILM@', still))                        # a PDF cannot play the film
        r[key + '_pdf'] = pdf(r[key], os.path.join(out, key + '.pdf'))
        if movie:
            with open(r[key], 'w', encoding='utf-8') as f:
                f.write(body.replace('@FILM@', data_uri(movie['gif'], 'image/gif')))
    return {**r, 'film': movie}
