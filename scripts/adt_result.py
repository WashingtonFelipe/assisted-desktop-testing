"""What a session proved, in a form the agent can act on, and the comparison with the round before it."""
import json, os

LIMIT = 3                                               # the same check failing this many rounds in a row means the cause is not understood


def records(session):
    path = os.path.join(session, 'steps.jsonl')
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8') as f:
        return [json.loads(x) for x in f if x.strip()]


def config(session):
    with open(os.path.join(session, 'config.json'), encoding='utf-8') as f:
        return json.load(f)


def before(session):
    """the session this one repeats"""
    p = config(session).get('retest_of')
    return p if p and os.path.exists(os.path.join(p, 'config.json')) else None


def rounds(session):
    """oldest first"""
    r = [os.path.abspath(session)]
    while before(r[0]) and before(r[0]) not in r:
        r.insert(0, before(r[0]))
    return r


def title(step):
    return step.get('note') or ' '.join(str(x) for x in (step.get('action'), step.get('text') or (step.get('target') or {}).get('text') or step.get('file') or step.get('window') or '') if x)


def outcome(session):
    """title -> what happened. Checks always count; another step counts only when it stopped the test"""
    r = {}
    recs = [x for x in records(session) if x['step']['action'] != 'start']
    for i, x in enumerate(recs):
        s = x['step']
        if s['action'] != 'check' and (x['ok'] or s.get('optional') or i < len(recs) - 1):       # a step that failed and was sent again in another way is not a result
            continue
        item = {'step': x['n'], 'title': title(s), 'ok': x['ok']}
        if not x['ok']:
            item.update({k: x[k] for k in ('expected', 'observed', 'error') if x.get(k) is not None})
            item['picture'] = os.path.join(session, 'shots', x['shot']) if x.get('shot') else None
            item['steps_before'] = [title(y['step']) for y in recs[max(0, i - 4):i]]
        r[item['title']] = item
    return r


def result(session):
    session = os.path.abspath(session)
    chain = rounds(session)
    all_ = [outcome(s) for s in chain]
    now, old = all_[-1], all_[-2] if len(all_) > 1 else {}
    ok, bad = [k for k, v in now.items() if v['ok']], [v for v in now.values() if not v['ok']]
    for v in bad:
        n = 0
        for o in reversed(all_):
            if v['title'] not in o or o[v['title']]['ok']:
                break
            n += 1
        v['rounds_failing'] = n
    r = {'ok': True, 'verdict': 'failed' if bad else 'passed' if ok else 'no verdict', 'round': len(chain), 'session': session, 'passed': ok, 'failed': bad}
    if old:
        r.update(fixed=[k for k in ok if k in old and not old[k]['ok']], broken=[v['title'] for v in bad if v['title'] in old and old[v['title']]['ok']],
                 still_failing=[v['title'] for v in bad if v['title'] in old and not old[v['title']]['ok']], not_run_this_time=[k for k in old if k not in now])
    if any(v['rounds_failing'] >= LIMIT for v in bad):
        r['next'] = 'the same check failed in %d rounds: stop changing things, show the user what was tried and what is still unknown' % LIMIT
    elif bad:
        r['next'] = 'open the picture, find the cause, show it. Change the source only if the user allowed it. Then build, restore the test data and run: adt.py retest --from "%s" --session NEW_FOLDER' % session
    elif r.get('not_run_this_time'):
        r['next'] = 'some checks of the round before did not run: run them before saying that it passed'
    else:
        r['next'] = 'document it with adt.py finish' if ok else 'there is no check: add at least one'
    with open(os.path.join(session, 'result.json'), 'w', encoding='utf-8') as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    return r


def steps_of(session):
    """the steps to repeat: without looking around, and without the attempts that failed and were sent again"""
    recs = [x for x in records(session) if x['step']['action'] not in ('start', 'tree', 'windows')]
    return [x['step'] for i, x in enumerate(recs) if x['ok'] or x['step']['action'] == 'check' or x['step'].get('optional') or i == len(recs) - 1]
