"""Drives the sample apps from end to end. Each has one bug on purpose, and the test passes only if the skill finds it."""
import glob, json, os, shutil, subprocess, sys, tempfile, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.mkdtemp(prefix='adt_smoke_')


def adt(*args):
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'adt.py'), *args], capture_output=True, text=True, encoding='utf-8')
    try:
        return json.loads(r.stdout)
    except ValueError:
        sys.exit('adt.py %s\n%s\n%s' % (args[0], r.stdout[-1500:], r.stderr[-1500:]))


def run(name, start, steps, bugs):
    session = os.path.join(TMP, name)
    r = adt('start', *start, '--session', session)
    if not r['ok']:
        sys.exit('%s did not start: %s' % (name, r))
    try:
        done = adt('step', '--session', session, json.dumps(steps)).get('results', [])
    finally:
        adt('stop', '--session', session)
    failed = [r['step'].get('note', r['step']['action']) for r in done if not r['ok']]
    print(name, '%d of %d steps,' % (len(done), len(steps)), 'failed:', failed)
    if len(done) != len(steps) or failed != bugs:
        sys.exit('%s: expected to fail only %s' % (name, bugs))


def main():
    exe = os.path.join(TMP, 'SampleOrders.exe')
    csc = glob.glob(os.path.join(os.environ['WINDIR'], r'Microsoft.NET\Framework64\v4*\csc.exe'))[-1]
    subprocess.run([csc, '/nologo', '/target:winexe', '/out:' + exe, os.path.join(ROOT, 'assets', 'sample-app', 'SampleOrders.cs')], check=True)
    with open(os.path.join(ROOT, 'examples', 'csharp', 'steps.json'), encoding='utf-8') as f:
        run('desktop', ['--exe', exe], json.load(f), ['15% off: this one finds the bug'])
    lazbuild = shutil.which('lazbuild') or r'C:\lazarus\lazbuild.exe'
    if os.path.isfile(lazbuild):
        src = shutil.copytree(os.path.join(ROOT, 'assets', 'sample-lazarus'), os.path.join(TMP, 'lazarus_src'))
        subprocess.run([lazbuild, '--pcp=' + os.path.join(TMP, 'pcp'), os.path.join(src, 'products.lpi')], check=True, stdout=subprocess.DEVNULL)
        with open(os.path.join(ROOT, 'examples', 'lazarus', 'steps.json'), encoding='utf-8') as f:
            bugs = ['A negative price is refused: this one finds the bug', 'It is not in the file']
            steps = json.load(f) + [{'action': 'check', 'file': 'products.csv', 'text': 'Tea Example', 'exists': False, 'note': bugs[1]}]
            run('lazarus', ['--exe', os.path.join(src, 'bin', 'products.exe')], steps, bugs)
        first = adt('result', '--session', os.path.join(TMP, 'lazarus'))
        with open(os.path.join(src, 'umain.pas'), encoding='utf-8') as f:          # the fix, then the second round
            code = f.read()
        rule = 'if not TryStrToFloat(EdPrice.Text, Price, F) then'
        with open(os.path.join(src, 'umain.pas'), 'w', encoding='utf-8') as f:
            f.write(code.replace(rule, rule.replace(' then', ' or (Price < 0) then')))
        subprocess.run([lazbuild, '--pcp=' + os.path.join(TMP, 'pcp'), '-B', os.path.join(src, 'products.lpi')], check=True, stdout=subprocess.DEVNULL)
        os.remove(os.path.join(src, 'bin', 'products.csv'))
        second = adt('retest', '--from', os.path.join(TMP, 'lazarus'), '--session', os.path.join(TMP, 'lazarus2'))
        print('rounds', first['verdict'], '->', second.get('verdict'), 'fixed:', second.get('fixed'))
        if (first['verdict'], second.get('verdict'), second.get('fixed')) != ('failed', 'passed', bugs):
            sys.exit('the second round should fix only the bugs: %s' % second)
    else:
        print('lazarus skipped: lazbuild not found')
    with open(os.path.join(ROOT, 'examples', 'web-and-api', 'steps.json'), encoding='utf-8') as f:
        api = [s for s in json.load(f) if s['action'] == 'check' and 'json' in s.get('http', {})]
    server = subprocess.Popen([sys.executable, os.path.join(ROOT, 'assets', 'sample-web', 'app.py')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen('http://127.0.0.1:8765', timeout=1).close()
                break
            except OSError:
                time.sleep(.2)
        run('api', ['--api', 'http://localhost:8765'], api, ['The back end refuses zero'])
    finally:
        server.terminate()
    print('OK')


if __name__ == '__main__':
    main()
