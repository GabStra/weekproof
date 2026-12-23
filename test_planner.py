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
