"""Reads a project and reports FACTS about how it is built, so tests and code follow its own conventions."""
import collections, json, os, re, subprocess, time

SKIP = {'.git', 'node_modules', 'bin', 'obj', 'dist', 'build', '.venv', 'venv', '__pycache__', '.vs', '.idea', 'packages', '__history',
        '__recovery', 'target', '.gradle', '.assisted-testing', 'worktrees', 'vendor'}
LANG = {'.pas': 'Delphi/Pascal', '.dpr': 'Delphi/Pascal', '.cs': 'C#', '.vb': 'VB.NET', '.cpp': 'C++', '.cc': 'C++', '.h': 'C/C++ header', '.c': 'C',
        '.java': 'Java', '.kt': 'Kotlin', '.py': 'Python', '.ts': 'TypeScript', '.tsx': 'TypeScript', '.js': 'JavaScript', '.jsx': 'JavaScript',
        '.vue': 'Vue', '.svelte': 'Svelte', '.php': 'PHP', '.rb': 'Ruby', '.dart': 'Dart', '.go': 'Go', '.rs': 'Rust', '.frm': 'VB6', '.bas': 'VB6', '.prg': 'FoxPro/Harbour', '.sql': 'SQL'}
UI = {'.dfm': 'VCL form', '.fmx': 'FireMonkey form', '.lfm': 'Lazarus form', '.xaml': 'XAML view', '.axaml': 'Avalonia view', '.ui': 'Qt form', '.fxml': 'JavaFX view', '.frm': 'VB6 form',
      '.rc': 'Win32 resources'}
# (file pattern, text pattern, framework)
FRAMEWORKS = [(r'\.(dpr|dproj)$', r'fmx\.', 'FireMonkey (Delphi)'), (r'\.(dpr)$', r'\bforms\b', 'VCL (Delphi)'), (r'\.lpi$', '', 'Lazarus LCL'),
              (r'\.(cs|vb)proj$', r'UseWindowsForms>\s*true|System\.Windows\.Forms', 'Windows Forms'), (r'\.(cs|vb)proj$', r'UseWPF>\s*true|PresentationFramework', 'WPF'),
              (r'\.csproj$', r'UseWinUI>\s*true|WindowsAppSDK', 'WinUI 3'), (r'\.csproj$', r'UseMaui>\s*true', '.NET MAUI'), (r'\.csproj$', r'Avalonia', 'Avalonia'),
              (r'\.vcxproj$', r'UseOfMfc>\s*(Dynamic|Static)', 'MFC'), (r'(\.pro|CMakeLists\.txt)$', r'\bQt[56]?\b|QT\s*\+=', 'Qt'),
              (r'package\.json$', r'"electron"', 'Electron'), (r'tauri\.conf\.json$', '', 'Tauri'), (r'pubspec\.yaml$', r'flutter:', 'Flutter'),
              (r'(pom\.xml|\.gradle(\.kts)?)$', r'javafx', 'JavaFX'), (r'\.java$', r'import javax\.swing', 'Swing'), (r'\.vbp$', '', 'Visual Basic 6'),
              (r'package\.json$', r'"next"', 'Next.js'), (r'package\.json$', r'"react"', 'React'), (r'package\.json$', r'"vue"', 'Vue'), (r'package\.json$', r'"@angular/core"', 'Angular'),
              (r'package\.json$', r'"svelte"', 'Svelte'), (r'\.csproj$', r'BlazorWebAssembly|Components\.Web', 'Blazor'),
              (r'\.csproj$', r'Microsoft\.NET\.Sdk\.Web"', 'ASP.NET Core'), (r'package\.json$', r'"(express|fastify|koa)"', 'Node server'), (r'package\.json$', r'"@nestjs/core"', 'NestJS'),
              (r'(pom\.xml|\.gradle(\.kts)?)$', r'spring-boot', 'Spring Boot'), (r'(pom\.xml|\.gradle(\.kts)?)$', r'javax\.ws\.rs|jakarta\.ws\.rs|javaee|jakartaee', 'Java EE'),
              (r'(requirements.*\.txt|pyproject\.toml)$', r'\bdjango\b', 'Django'), (r'(requirements.*\.txt|pyproject\.toml)$', r'\bfastapi\b', 'FastAPI'),
              (r'(requirements.*\.txt|pyproject\.toml)$', r'\bflask\b', 'Flask'), (r'composer\.json$', r'laravel/framework', 'Laravel'), (r'go\.mod$', r'gin-gonic|labstack/echo|gofiber|go-chi', 'Go server'),
              (r'\.(dpr|pas)$', r'\buses\b[^;]*\b(Horse|MVCFramework)\b', 'Delphi REST server'),
              (r'\.py$', r'^\s*(import|from) (PyQt|PySide)', 'PyQt/PySide'), (r'\.py$', r'^\s*(import|from) tkinter', 'Tkinter'), (r'\.py$', r'^\s*import wx\b', 'wxPython')]
BUILD = [(r'(^|/)(build|compile|make)[\w-]*\.(bat|cmd|ps1|sh)$|(^|/)Makefile$', '{f}'), (r'\.dproj$', 'msbuild {f} /t:Build /p:Config=Debug   (after rsvars.bat of the Delphi version that owns the project)'), (r'\.dpr$', 'dcc32 {f}   (from the bin folder of the Delphi version that owns the project)'), (r'\.sln$', 'dotnet build {f}   or   msbuild {f}'),
         (r'package\.json$', 'see "scripts" in {f}'), (r'pom\.xml$', 'mvn -f {f} package'), (r'build\.gradle(\.kts)?$', 'gradlew build'),
         (r'CMakeLists\.txt$', 'cmake -S . -B build && cmake --build build'), (r'\.lpi$', 'lazbuild {f}'), (r'pyproject\.toml$', 'see {f}')]
FRONT = {'Next.js', 'React', 'Vue', 'Angular', 'Svelte', 'Blazor'}
BACK = {'ASP.NET Core', 'Node server', 'NestJS', 'Spring Boot', 'Java EE', 'Django', 'FastAPI', 'Flask', 'Laravel', 'Go server', 'Delphi REST server', 'Next.js'}
CI = re.compile(r'^(\.github/workflows/.+\.ya?ml|\.gitlab-ci\.yml|azure-pipelines\.yml|Jenkinsfile|bitbucket-pipelines\.yml)$', re.I)
TESTS = re.compile(r'\b(?:dunitx|dunit|xunit|nunit|mstest|junit|pytest|unittest|gtest|jest|vitest|playwright|cypress|flaui)\b', re.I)
LAYERS = re.compile(r'^(controllers?|services?|repositor(y|ies)|domain|models?|views?|viewmodels?|infra(structure)?|application|presentation|dao|entities|usecases?)$', re.I)
AGENT = ['AGENTS.md', 'CLAUDE.md', 'GEMINI.md', '.cursorrules', '.cursor/rules', '.github/copilot-instructions.md', 'CONTRIBUTING.md', '.editorconfig', 'README.md']
SQL = re.compile(r'\b(select\s+.{1,200}?\s+from|insert\s+into|update\s+\w+\s+set|delete\s+from)\b', re.I | re.S)


SKILLS = re.compile(r'(^|/)\.[\w-]+/(config/)?skills/')       # agent skills installed in the project are not its code


def listing(root):
    files, tracked = all_files(root)
    return [f for f in files if not SKILLS.search(f)], tracked


def all_files(root):
    try:
        r = subprocess.run(['git', '-C', root, 'ls-files', '-z'], capture_output=True, timeout=60)
        if r.returncode == 0 and r.stdout:
            return [f for f in r.stdout.decode('utf-8', 'replace').split('\0') if f and not SKIP & set(f.lower().split('/')[:-1])], True
    except Exception:
        pass
    files = []
    for d, sub, names in os.walk(root):
        sub[:] = [x for x in sub if x.lower() not in SKIP]
        files += [os.path.relpath(os.path.join(d, n), root).replace('\\', '/') for n in names]
    return files, False


def raw(root, f, limit=None):
    try:
        with open(os.path.join(root, f), 'rb') as h:
            return h.read(limit) if limit else h.read()
    except OSError:
        return b''


def encoding(b):
    if b.startswith(b'\xef\xbb\xbf'):
        return 'UTF-8 with BOM'
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return 'UTF-16'
    try:
        b.decode('ascii'); return 'ASCII'
    except UnicodeDecodeError:
        pass
    try:
        b.decode('utf-8'); return 'UTF-8'
    except UnicodeDecodeError:
        return 'ANSI (not UTF-8)'


def scan(root, dest=None):
    root = os.path.abspath(root)
    files, tracked = listing(root)
    ext = lambda f: os.path.splitext(f)[1].lower()
    langs = collections.Counter(LANG[ext(f)] for f in files if ext(f) in LANG)
    code = [f for f in files if ext(f) in LANG and LANG[ext(f)] != 'SQL']
    ui = [f for f in files if ext(f) in UI]
    fw = {}
    for f in files:
        for fp, tp, name in FRAMEWORKS:
            if name not in fw and re.search(fp, f, re.I) and (not tp or re.search(tp, raw(root, f, 200000).decode('latin-1'), re.I | re.M)):
                fw[name] = f
    # where the rules live: code beside a form (code-behind) x separate layers
    stems = {os.path.splitext(f)[0].lower() for f in ui}
    behind = [f for f in code if os.path.splitext(f)[0].lower() in stems or re.search(r'\.(xaml|designer)\.cs$', f, re.I)]
    sizes = {f: os.path.getsize(os.path.join(root, f)) for f in code if os.path.exists(os.path.join(root, f))}
    size = lambda fs: sum(sizes.get(f, 0) for f in fs)
    sample = sorted(behind, key=lambda f: -sizes.get(f, 0))[:150]
    with_sql = [f for f in sample if SQL.search(raw(root, f, 400000).decode('latin-1'))]
    layers = sorted({p for f in code for p in f.split('/')[:-1] if LAYERS.match(p)})[:12]
    share = round(100 * size(behind) / max(size(code), 1))
    if not ui and set(fw) & (FRONT | BACK):
        style = 'web or back end: read the routes first, then one screen and the service it calls' + (' (layers: %s)' % ', '.join(layers) if layers else '')
    elif not ui:
        style = 'no form files found: read the entry point to see how windows are created'
    elif share >= 50:
        style = 'code-behind: most code lives beside the forms; add changes in the form unit, the way the project does'
    elif layers and share < 30:
        style = 'layered: UI files are thin; put rules in the existing layer, not in the form'
    else:
        style = 'mixed: open a similar recent change before choosing where code goes'
    manifests = [f for f in files if re.search(r'(package\.json|\.(cs|vb)proj|pom\.xml|\.gradle(\.kts)?|requirements.*\.txt|pyproject\.toml|\.dpr|\.dproj)$', f, re.I)]
    tests = {m.lower() for f in manifests for m in TESTS.findall(raw(root, f, 200000).decode('latin-1'))} | {m.group(0).lower() for f in files if (m := TESTS.search(os.path.basename(f)))}
    test_files = [f for f in code if re.search(r'(^|[/._-])(tests?|specs?)([/._-]|$)|Tests?\.\w+$', f)]
    ids = sum(len(re.findall(r'data-testid|AutomationId', raw(root, f, 300000).decode('latin-1'))) for f in (ui + [x for x in code if ext(x) in ('.tsx', '.jsx', '.vue', '.svelte', '.html')])[:400])
    kinds = [k for k, s in (('desktop', set(fw) - FRONT - BACK), ('web page', set(fw) & FRONT), ('back end', set(fw) & BACK)) if s]
    enc = collections.Counter(encoding(raw(root, f)) for f in sorted(code)[:: max(1, len(code) // 200)])
    eol = collections.Counter('CRLF' if b'\r\n' in raw(root, f, 4000) else 'LF' for f in sorted(code)[:: max(1, len(code) // 200)])
    exes = []
    for d, sub, names in os.walk(root):
        sub[:] = [x for x in sub if x not in ('.git', 'node_modules', 'worktrees')]
        exes += [os.path.join(d, n) for n in names if n.lower().endswith('.exe')]
    exes = sorted(exes, key=os.path.getmtime, reverse=True)[:8]
    commits = []
    if tracked:
        r = subprocess.run(['git', '-C', root, 'log', '-8', '--format=%s'], capture_output=True)
        commits = r.stdout.decode('utf-8', 'replace').splitlines()
    modern = {'WPF', 'WinUI 3', 'Avalonia', 'Qt', 'Electron', 'Tauri', 'Flutter', 'JavaFX', 'Swing', 'FireMonkey (Delphi)', 'PyQt/PySide', '.NET MAUI'}
    p = {'project': os.path.basename(root), 'scanned': time.strftime('%Y-%m-%d %H:%M'), 'files': len(files), 'languages': dict(langs.most_common(8)),
         'kinds': kinds, 'frameworks': fw, 'ui_files': dict(collections.Counter(UI[ext(f)] for f in ui)),
         'suggested_backend': 'uia' if set(fw) - FRONT - BACK and not set(fw) - FRONT - BACK - modern else 'auto',
         'architecture': {'reading': style, 'code_beside_forms_percent': share, 'forms_with_sql': '%d of %d largest' % (len(with_sql), len(sample)),
                          'layer_folders': layers, 'largest_files_kb': [[f, sizes[f] // 1024] for f in sorted(sizes, key=sizes.get, reverse=True)[:6]]},
         'conventions': {'encoding': dict(enc), 'line_endings': dict(eol), 'read_first': [f for f in AGENT if os.path.exists(os.path.join(root, f))],
                         'recent_commits': commits},
         'build': [cmd.format(f=f) for f in files for pat, cmd in BUILD if re.search(pat, f)][:8],
         'tests_found': sorted(tests), 'test_files': len(test_files), 'test_ids_in_screens': ids, 'ci': [f for f in files if CI.match(f)][:5],
         'executables': [{'path': os.path.relpath(e, root), 'modified': time.strftime('%Y-%m-%d %H:%M', time.localtime(os.path.getmtime(e)))} for e in exes],
         'known_lessons': os.path.exists(os.path.join(root, '.assisted-testing', 'KNOWLEDGE.md'))}
    dest = dest or os.path.join(root, '.assisted-testing')
    os.makedirs(dest, exist_ok=True)
    p['profile_file'] = os.path.join(dest, 'project-profile.json')
    with open(p['profile_file'], 'w', encoding='utf-8') as h:
        json.dump(p, h, ensure_ascii=False, indent=1)
    return p
