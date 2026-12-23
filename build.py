"""Bundle the recorded run and its checked alternatives for a file:// demo."""
import json
from pathlib import Path
from planner import check, sessions

def bundle(trace):
    profile = trace['profile']
    history = profile['history'] + profile['late_sync']
    alternatives = {}
    for key, picks in trace['allowed'].items():
        errors = check(profile, picks, history)
        if errors:
            raise ValueError(errors)
        alternatives[key] = sessions(profile, picks)
    if json.loads(json.dumps(alternatives[trace['decision']['id']])) != trace['plan']:
        raise ValueError('Recorded decision and plan disagree')
    return {**trace, 'alternatives': alternatives}

if __name__ == '__main__':
    data = bundle(json.loads(Path('trace.json').read_text()))
    payload = json.dumps(data, separators=(',', ':')).replace('<', r'\u003c')
    page = Path('template.html').read_text().replace('/*CALENDAR*/', Path('calendar.js').read_text()).replace('/*TRACE*/null', payload)
    Path('index.html').write_text(page)
