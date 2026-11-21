import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"projects"))
"""Verify SQL outputs independently and exercise real database constraints."""
import json
import sqlite3
import sys
import tempfile
import unittest
from collections import defaultdict
from contextlib import closing
from pathlib import Path
PROJECTS = Path(__file__).resolve().parents[1] / 'projects'
sys.path.insert(0, str(PROJECTS))
from common import read_csv
from run_all import load
from warehouse import build

class SQLTests(unittest.TestCase):

    def test_each_database_enforces_duplicate_and_domain_constraints(self):
        cases = {'valorant': ('INSERT INTO fact_rounds SELECT * FROM fact_rounds LIMIT 1', "UPDATE fact_rounds SET winner_team = 'NONPARTICIPANT'", 'UPDATE fact_rounds SET round_number = 0')}
        for name, statements in cases.items():
            with self.subTest(project=name), tempfile.TemporaryDirectory() as folder:
                load(name).run(output=folder)
                with closing(sqlite3.connect(Path(folder) / 'warehouse.sqlite')) as conn:
                    conn.execute('PRAGMA foreign_keys = ON')
                    self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])
                    for sql in statements:
                        with self.assertRaises(sqlite3.IntegrityError):
                            conn.execute(sql)
                        conn.rollback()
if __name__ == '__main__':
    unittest.main()
