import json
import unittest
from pathlib import Path
from planner import check

class CalendarChecks(unittest.TestCase):
    def setUp(self):
        self.p = json.loads(Path('athlete.json').read_text())
        self.draft = {'Mon':'tempo','Wed':'gym','Sat':'base'}

    def test_sunday_sync_changes_monday(self):
        history = self.p['history']
        self.assertEqual(check(self.p,self.draft,history),[])
        history += self.p['late_sync']
        self.assertIn('Mon intervals follow a hard ride on 2027-01-03',check(self.p,self.draft,history))
        self.assertEqual(check(self.p,dict(self.draft,Mon='gym',Wed='tempo'),history),[])

    def test_incomplete_ride_does_not_block(self):
        ride = dict(self.p['late_sync'][0], completed=False)
        self.assertEqual(check(self.p,self.draft,[ride]),[])

    def test_slot_overflow(self):
        self.p['slots']['Mon'] = 20
        self.assertIn('Mon exceeds available minutes', check(self.p,self.draft,[]))

    def test_saved_choices_are_checked(self):
        from build import bundle
        t = json.loads(Path('trace.json').read_text())
        result = bundle(t)
        for rows in result['alternatives'].values():
            self.assertEqual([x['kind'] for x in rows],['strength','intervals','endurance'])
        t['plan'][0]['minutes'] += 1
        with self.assertRaises(ValueError):
            bundle(t)
