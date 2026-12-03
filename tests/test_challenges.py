import hashlib
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]

def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()

class ChallengeTests(unittest.TestCase):
    def test_original_records_match_displayed_counts_and_source_hashes(self):
        data=json.loads((ROOT/'examples/online_challenges.json').read_text())
        self.assertEqual({r['source_id'] for r in data['records']},{1723,1444,772,1629,1324,1388})
        for r in data['records']:
            source=r['source'];raw=(ROOT/source['evidence']).read_bytes();e=json.loads(raw);h=r['historical']
            self.assertEqual(hashlib.sha256(raw).hexdigest(),source['evidence_sha256'])
            self.assertEqual(e['source_run_sha256'],data['source_hashes'])
            self.assertTrue(source['retained_in_1080'])
            for key,prefix in [('edu_record','edu'),('self_record','self')]:
                original=e[key]
                self.assertEqual(hashlib.sha256(canonical(original)).hexdigest(),source[prefix+'_record_sha256'])
                self.assertEqual(original['problem_id'],r['source_id'])
                self.assertEqual(original['total_rollouts'],20)
                self.assertEqual(original['correct_rate'],h[prefix+'_rollout_rate'])
                self.assertAlmostEqual(original['correct_rate']*20,h[prefix+'_verified_rollouts'])
                self.assertEqual(original['problem'],r['problem_original'])
            self.assertEqual(e['self_record']['teacher_turns'],0)
            self.assertGreaterEqual(h['teacher_turns'],2)
            self.assertGreaterEqual(h['edu_rollout_rate'],.85)
            self.assertIn('not independent',h['metric'])

    def test_fresh_inputs_are_separate_from_archived_trajectories(self):
        records=json.loads((ROOT/'examples/online_challenges.json').read_text())['records']
        seeds=json.loads((ROOT/'examples/challenge_seeds.json').read_text())
        self.assertEqual(seeds,[{'problem':r['problem'],'reference':r['reference']} for r in records])
        for r in records:
            self.assertNotIn('best_trajectory',r)
            self.assertNotIn('turns',r)
            self.assertTrue(r['reference'] and r['problem_zh'])
            self.assertEqual(r['profiles']['original']['rollouts'],20)
            self.assertEqual(r['profiles']['original']['depth'],10)
            self.assertEqual(r['profiles']['quick']['rollouts'],8)
            self.assertEqual(r['profiles']['quick']['depth'],4)
        recurrence=next(r for r in records if r['id']=='positive-recurrence')
        self.assertIn('(n=0,1,2,\\ldots)',recurrence['problem'])
        self.assertIn('normalization',recurrence)
        for r in records:
            if r['tier']=='stretch':self.assertIn('review_note',r)
