"""What would make this project easier to test, from evidence only. It suggests; it never changes the project.

The evidence comes from the profile written by "scan" and from the steps of the sessions that already ran.
"""
import glob, json, os


def steps(project):
    for f in sorted(glob.glob(os.path.join(project, '.assisted-testing', 'sessions', '*', 'steps.jsonl'))):
        with open(f, encoding='utf-8') as h:
            yield from (json.loads(x) for x in h)


def suggest(project, profile):
    S = list(steps(project))
    kinds, r = profile.get('kinds', []), []

    def add(key, title, why, gain, change):
        r.append({'id': key, 'suggestion': title, 'evidence': why, 'benefit': gain, 'what_would_change': change})
    act = lambda r_: r_['step'].get('action')
    points = [x for x in S if act(x) == 'click_xy']
    if len(points) >= 2:
        add('names-for-drawn-controls', 'Give a name to what is drawn', '%d clicks of earlier sessions had to use a point of the picture: %s' % (len(points), '; '.join(sorted({x['step'].get('reason', '?') for x in points})[:5])),
            'The test finds the control by name, even if the layout moves', 'Accessible name (UI Automation, or an answer to WM_GETTEXT) in the component that draws. No visual change')
    blind = [x for x in S if act(x) in ('set_text', 'select', 'click') and set(x['step'].get('target') or {}) == {'class', 'index'}]
    if len(blind) >= 3:
        add('ids-for-fields', 'Give a stable id to the fields', '%d steps found the field by its position, because it has no name or label' % len(blind), 'Adding a field no longer breaks the test',
            'Automation id, or the name of the component readable from outside' if 'desktop' in kinds else 'data-testid or a label linked to the field')
    if 'web page' in kinds and not profile.get('test_ids_in_screens'):
        add('web-test-ids', 'Use data-testid on the main buttons and fields', 'No data-testid was found in the screens', 'Tests survive changes of text and layout', 'One attribute in each main control')
    eye = [x for x in S if x.get('by_eye')]
    if eye:
        add('readable-results', 'Let the test read the result', '%d checks were read in the picture: %s' % (len(eye), '; '.join(sorted({x['step'].get('note', '?') for x in eye})[:4])), 'The check stops depending on the eye of the agent',
            'A control with text, a line in a log or a read-only query')
    if not profile.get('test_files'):
        add('automatic-rules-test', 'Start automatic tests of the rules', 'No test file was found in the project', 'A calculation that breaks is found before the app opens', 'A separate test project, starting with one rule that already had a bug. The app does not change')
    elif not profile.get('ci'):
        add('run-on-every-change', 'Run the tests on every change', '%d test files exist, and no pipeline was found to run them' % profile['test_files'], 'Nobody has to remember to run them', 'One pipeline file in the repository')
    if 'back end' in kinds:
        add('same-rule-in-back-end', 'Check in the back end what the screen refuses', 'The project has a back end: what only the screen validates can be bypassed', 'No invalid record enters by another path', 'Nothing yet: one "check" with "http" for each refusal of the screen. Fix only what fails')
    slow = sorted((x for x in S if x.get('ok') and x.get('seconds', 0) >= 6 and act(x) not in ('wait', 'wait_window')), key=lambda x: -x['seconds'])[:3]
    if slow:
        add('slow-steps', 'Look at the slow steps', '; '.join('%s: %s s' % (x['step'].get('note') or act(x), x['seconds']) for x in slow), 'Faster screens for the user and shorter tests', 'Measure first. The cause is not known yet')
    if S:
        add('repeatable-run', 'Keep the approved steps as a regression test', '%d steps already ran in this project' % len(S), 'The same path runs again after each change, with one command', 'A steps file inside .assisted-testing and a test record that is restored before each run')
    if not profile.get('conventions', {}).get('read_first'):
        add('rules-for-agents', 'Write the rules of the project in AGENTS.md', 'No file of rules was found', 'Any AI tool follows the way the team works, without asking again', 'One text file, written with you')
    return r
