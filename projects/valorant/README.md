# Reading the VALORANT code

[Project overview](../../README.md) · [Walkthrough](../../docs/walkthrough.md) · [PDF guide](../../docs/walkthrough.pdf)

Use [the main README](../../README.md) to run the fixture. The [walkthrough](../../docs/walkthrough.md) / [PDF](../../docs/walkthrough.pdf) includes examples of duplicates, conflicting outcomes and missing first kills.

## Start with a single event

Open `data/rounds.json` and inspect one record. Its match ID, map number and round number identify the round. The attacking team, defending team, winner and optional first-kill team describe what happened. These are generated events for fictional teams.

Read `validate` in `pipeline.py`, then `clean` in `../common.py`. Validation happens before duplicate detection. That means an invalid early row does not reserve its key and prevent a later valid row from being accepted. Once a valid payload is accepted, an identical copy is skipped and a differing copy is quarantined.

Back in `pipeline.py`, follow the grouping by match and map number. The code checks map name and participants across the entire group. The accepted rounds become facts only after that relationship check.

## Database relationships

| Table | What one row represents |
| --- | --- |
| `dim_teams` | One team identifier. |
| `dim_maps` | One map number within a match, with its map name. |
| `map_teams` | One team's participation in one match-map. |
| `fact_rounds` | One accepted round and its side/outcome information. |
| `quarantine` | One rejected payload with its source hash, row number and reason. |

Read `sql/schema.sql` to see why participation is its own relationship. A winner should belong to this map, not merely exist somewhere in the dataset. Composite foreign keys enforce that distinction.

## Reports and tests

`sql/map_metrics.sql` calculates attack-side wins and first-kill conversion by map name. `sql/quarantine_summary.sql` groups rejected records by reason. `../warehouse.py` protects the previous database during a failed load, but the entire output folder is not an atomic report bundle.

`generate_fixture.py` creates the repeatable example and deliberate errors. The tests under `../../tests/` exercise known failures, not just a successful happy path. The quarantine-lineage test compares stored JSON and row numbers with the rejected input evidence.

The next unresolved design problem is correction handling: when a source supplies two different valid outcomes for the same round, this project retains the first rather than deciding which is authoritative. A real adapter would need a documented version or correction policy.
