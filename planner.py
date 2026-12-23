"""Generate a draft locally. No credentials, uploads or calendar writes."""
import argparse
import itertools
import json
import urllib.request
from datetime import date, timedelta
from pathlib import Path

DAYS = 'Mon Tue Wed Thu Fri Sat Sun'.split()
# Each block is (minutes, instruction). The model never writes durations or dates.
LIBRARY = {
    'spin': ('intervals', [(8,'Easy warm-up'),(18,'3 rounds of 3 min brisk + 3 min easy'),(4,'Cool down')]),
    'tempo': ('intervals', [(10,'Easy warm-up'),(20,'4 rounds of 2 min brisk + 3 min easy'),(5,'Cool down')]),
    'core': ('strength', [(5,'Gentle mobility'),(15,'Alternate dead bugs and bird dogs with rest'),(5,'Easy mobility')]),
    'gym': ('strength', [(5,'Gentle mobility'),(20,'Light rows and presses with rest between sets'),(5,'Easy mobility')]),
    'base': ('endurance', [(10,'Ease in'),(30,'Conversational cycling'),(10,'Cool down')]),
    'long': ('endurance', [(10,'Ease in'),(40,'Conversational cycling'),(10,'Cool down')])
}


def minutes(key):
    return sum(t for t, _ in LIBRARY[key][1])


def sessions(profile, picks):
    start = date.fromisoformat(profile['week'])
    if start.weekday() or not set(picks) <= set(DAYS):
        raise ValueError('Expected a Monday start and known weekdays')
    return [dict(day=d, date=str(start+timedelta(days=i)), key=picks[d],
                 kind=LIBRARY[picks[d]][0], minutes=minutes(picks[d]), blocks=LIBRARY[picks[d]][1])
            for i, d in enumerate(DAYS) if d in picks]


def check(profile, picks, history):
    rows = sessions(profile, picks)
    errors = []
    if set(picks) != set(profile['slots']):
        errors.append('Use the three available days exactly once')
    if sorted(r['kind'] for r in rows) != ['endurance','intervals','strength']:
        errors.append('Expected one ride of each type and one gym session')
    hard = {date.fromisoformat(x['date']) for x in history
            if x['completed'] and x['kind'] == 'intervals'}
    for r in rows:
        if r['minutes'] > profile['slots'].get(r['day'],0):
            errors.append(f"{r['day']} exceeds available minutes")
        day = date.fromisoformat(r['date'])
        if r['kind'] == 'intervals':
            if day - timedelta(days=1) in hard:
                errors.append(f"{r['day']} intervals follow a hard ride on {day-timedelta(days=1)}")
            hard.add(day)
    return errors


def ask(role, instruction, facts, keys, choices):
    schema = {'type':'object','additionalProperties':False,'required':keys,
              'properties':{k:{'type':'string','enum':choices} for k in keys}}
    body = dict(model='coach', temperature=0, seed=7, max_tokens=256,
                messages=[dict(role='system',content=instruction),
                          dict(role='user',content=json.dumps(facts))],
                response_format={'type':'json_schema','json_schema':{'name':role,'schema':schema,'strict':True}})
    request = urllib.request.Request('http://127.0.0.1:18874/v1/chat/completions',
                                     json.dumps(body).encode(),{'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=90) as response:
        result = json.loads(json.load(response)['choices'][0]['message']['content'])
    if set(result) != set(keys) or any(v not in choices for v in result.values()):
        raise ValueError('Invalid agent output')
    return result


def generate(p):
    initial = {k:v for k,v in p.items() if k != 'late_sync'}
    initial['catalog'] = {k:[v[0],minutes(k)] for k,v in LIBRARY.items()}
    draft = ask('planner','Choose one catalog key per available day. Respect the goal and time caps. '
                'Use each category exactly once. Prefer durations already completed for each category.',
                initial,list(p['slots']),list(LIBRARY))
    print('Planner',draft,flush=True)
    history = p['history'] + p['late_sync']
    issues = check(p,draft,history)
    print('After sync',issues,flush=True)
    options = {}
    for seq in itertools.permutations(draft.values()):
        picks = dict(zip(draft,seq))
        if not check(p,picks,history):
            options[str(len(options)+1)] = picks
    if not options:
        raise ValueError('No valid rearrangement. Ask the athlete to revise availability.')
    # Allow a shorter alternative without changing session type or adding work.
    for candidate in list(options.values()):
        for day, key in candidate.items():
            for other in LIBRARY:
                if LIBRARY[other][0] == LIBRARY[key][0] and minutes(other) < minutes(key):
                    alternative = {**candidate, day: other}
                    if not check(p, alternative, history):
                        options[str(len(options)+1)] = alternative
    review = dict(initial,history=history,draft=draft,violations=issues,allowed=options)
    decision = ask('reviewer','Independently review the draft against updated history. No consecutive '
                   'interval days, even across weeks. Choose the valid schedule closest to preferences. Prefer the previous completed endurance duration over a longer ride, '
                   'or HOLD if it conflicts with the goal. Return its ID.',review,['id'],[*options,'HOLD'])
    if decision['id'] == 'HOLD':
        raise ValueError('Reviewer requested clarification')
    final = options[decision['id']]
    if check(p,final,history):
        raise ValueError('Release check failed')
    return dict(model='Qwen3.5-9B-Q6_K',profile=p,draft=sessions(p,draft),issues=issues,
                allowed=options,decision=decision,plan=sessions(p,final))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--profile',default='athlete.json')
    args = parser.parse_args()
    result = generate(json.loads(Path(args.profile).read_text()))
    print('Reviewer',result['decision'])
    Path('trace.json').write_text(json.dumps(result,indent=2)+'\n')
