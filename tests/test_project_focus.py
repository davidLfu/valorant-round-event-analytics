import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"projects"))
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from run_all import load

class FocusTests(unittest.TestCase):

    def test_quarantine_table_preserves_payload_and_lineage(self):
        module = load('valorant')
        with tempfile.TemporaryDirectory() as folder:
            result = module.run(output=folder)
            rejected = json.loads((Path(folder) / 'quarantine.json').read_text())
            with closing(sqlite3.connect(Path(folder) / 'warehouse.sqlite')) as conn:
                records = conn.execute('SELECT row_number,reason,record_json,source_sha256 FROM quarantine ORDER BY quarantine_id').fetchall()
            self.assertEqual(len(records), result['rejected_rows'])
            for actual, expected in zip(records, rejected):
                self.assertEqual(actual[0], expected['row_number'])
                self.assertEqual(actual[1], expected['reason'])
                self.assertEqual(json.loads(actual[2]), expected['record'])
                self.assertEqual(actual[3], result['source_sha256'])
if __name__ == '__main__':
    unittest.main()
