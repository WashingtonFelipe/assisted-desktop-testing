"""Copies this skill to the folder that your AI tool reads.

    python install.py                      every tool, for this user
    python install.py --tool cursor        one tool
    python install.py --project C:\\work\\app  inside one project, to share it with the team
"""
import argparse, os, shutil, sys

NAME, HERE = 'assisted-desktop-testing', os.path.dirname(os.path.abspath(__file__))
TOOLS = {  # tool: (inside a project, for the user)
    'claude': ('.claude/skills', '~/.claude/skills'),
    'cursor': ('.cursor/skills', '~/.cursor/skills'),
    'codex': ('.agents/skills', '~/.agents/skills'),
    'gemini': ('.gemini/skills', '~/.gemini/skills'),
    'antigravity': ('.agents/skills', '~/.gemini/config/skills'),
    'copilot': ('.github/skills', '~/.copilot/skills'),
}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--tool', choices=sorted(TOOLS), action='append')
    p.add_argument('--project', help='project folder')
    p.add_argument('--dest', help='any other skills folder')
    a = p.parse_args()
    if a.dest:
        roots = [a.dest]
    else:
        roots = [os.path.join(a.project, TOOLS[t][0]) if a.project else os.path.expanduser(TOOLS[t][1]) for t in a.tool or TOOLS]
    for root in dict.fromkeys(os.path.abspath(r) for r in roots):
        dest = os.path.join(root, NAME)
        if os.path.normcase(dest) == os.path.normcase(HERE):
            continue
        if os.path.isdir(dest):
            if not os.path.isfile(os.path.join(dest, 'SKILL.md')):
                print('skipped, the folder holds something else:', dest)
                continue
            shutil.rmtree(dest)                       # an older copy of this same skill
        shutil.copytree(HERE, dest, ignore=shutil.ignore_patterns('__pycache__', '.git', '*.pyc', 'evals', 'examples', 'tests', '.github', '.gitignore', '.gitattributes', 'CHANGELOG.md', 'CONTRIBUTING.md'))
        print('installed:', dest)


if __name__ == '__main__':
    main()
