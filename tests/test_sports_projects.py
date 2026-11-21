import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"projects"))
"""Behavior tests for the three Python and SQL sports data projects."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
PROJECTS = Path(__file__).resolve().parents[1] / 'projects'
sys.path.insert(0, str(PROJECTS))
from common import clean, read_csv, wilson
from run_all import load
valorant = load('valorant')

class SportsTests(unittest.TestCase):

    def test_key_replay_and_conflict_are_different(self):
        rows = [dict(id=1, value=2), dict(id=1, value=2), dict(id=1, value=3)]
        accepted, rejected, duplicates = clean(rows, ('id',), lambda r: None)
        self.assertEqual((len(accepted), len(rejected), duplicates), (1, 1, 1))

    def test_valorant_round_facts_reference_unique_maps(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            report = valorant.run(output=output)
            self.assertEqual((report['accepted_rows'], report['duplicate_rows'], report['rejected_rows']), (338, 1, 2))
            maps = read_csv(output / 'dim_maps.csv')
            keys = {(r['match_id'], r['map_number']) for r in maps}
            self.assertEqual(len(keys), 16)
            facts = read_csv(output / 'fact_rounds.csv')
            self.assertTrue(all(((r['match_id'], r['map_number']) in keys for r in facts)))
            self.assertTrue(all((r['contiguous_from_one'] == 'True' for r in read_csv(output / 'map_health.csv'))))

    def test_valorant_unknown_first_kill_is_excluded_from_denominator(self):
        base = json.loads((PROJECTS / 'valorant/data/rounds.json').read_text())[0]
        rows = [dict(base, round_number=1, first_kill_team='alpha', winner_team='alpha'), dict(base, round_number=2, first_kill_team=None, winner_team='bravo')]
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'input.json'
            source.write_text(json.dumps(rows))
            valorant.run(source, Path(folder) / 'output')
            metric = read_csv(Path(folder) / 'output/map_metrics.csv')[0]
            self.assertEqual(metric['rounds'], '2')
            self.assertEqual(metric['known_first_kill_rounds'], '1')
            self.assertEqual(metric['first_kill_conversion_rate'], '1.0')

    def test_inconsistent_map_metadata_quarantines_entire_map(self):
        base = json.loads((PROJECTS / 'valorant/data/rounds.json').read_text())[0]
        rows = [base, dict(base, round_number=2, map_name='different-map')]
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'input.json'
            source.write_text(json.dumps(rows))
            report = valorant.run(source, Path(folder) / 'output')
            self.assertEqual(report['accepted_rows'], 0)
            self.assertEqual(report['rejected_rows'], 2)

    def test_wilson_handles_small_samples_and_empty_cohort(self):
        self.assertEqual(wilson(0, 0), (None, None))
        low, high = wilson(0, 1)
        self.assertEqual(low, 0)
        self.assertGreater(high, 0.7)
if __name__ == '__main__':
    unittest.main()
