# VALORANT | Round-Event Quality and Analytics Mart

**Question:** Can an esports round feed be safely transformed into map-level attack win rates and first-kill conversion rates?

**Stack:** Python standard library + SQLite SQL. No external packages or database server required.

## Run from the portfolio root

```text
python projects/valorant/pipeline.py
```

Optional fixture rebuild:

```text
python projects/valorant/generate_fixture.py
```

## Data disclosure

**All records are synthetic.** Teams alpha/bravo and series IDs are fictional. Map names provide context; results do not describe VCT teams or real matches. `generate_fixture.py` uses a fixed seed and simplified regulation/overtime-shaped scoring, with deliberate duplicate and malformed events. The schema is an original project contract, not a Riot or GRID schema. No credentials or scraped esports data are used.

[Riot's official esports data page](https://riotesportsdata.com/en-us/valorant/) identifies GRID as its official VALORANT esports data partner. A real adapter would require a permitted data source and verified schema. This project does not claim official feed integration.

## Engineering design

Round grain: `(match_id, map_number, round_number)`. Validate participants, winner membership, positive round and map numbers, and optional first-kill team membership. Skip exact duplicates; quarantine key conflicts. Quarantine an entire map if its name or participants disagree across rounds, preventing inconsistent dimension joins.

Outputs separate map dimensions from round facts. `map_health.csv` flags noncontiguous round sequences. Rebuilding from the same snapshot is deterministic and does not append duplicate rows. This is a batch reconstruction, not a streaming or persistent incremental consumer.

Attack win rate = attack wins / accepted rounds. First-kill conversion = rounds won by the first-kill team / rounds with a known first-kill team. Report numerator and denominator alongside rates. Unknown first-kill events are excluded only from the conversion metric.

## Limits and next contribution

Map-health checks do not prove a match is complete. No full scoring-state, side-switch, economy, agent, patch, roster, event-time, or late-correction validation exists. Round outcomes are dependent; illustrative Wilson intervals do not model map/team clustering. These outputs make no claims about real map balance or team ability.

Next: implement a scoring-state validator that catches rounds after a legal map finish, distinguishes partial feeds, and tests overtime transitions. Then add source-event IDs, ingestion timestamps, and explicit correction versions.

**Interview demo:** Replay a duplicate; introduce a conflicting winner; show missing-first-kill denominator behavior; explain why incomplete feeds can bias map statistics.

## SQL integration

The pipeline now builds `output/warehouse.sqlite` using `sql/schema.sql`. Analysis queries are stored in this project's `sql/` directory and run automatically. See the [SQL walkthrough](https://github.com/davidLfu/sports-data-portfolio/blob/main/projects/SQL_GUIDE.md) for tables, keys, metrics, and example commands.

## Primary focus: data quality and traceability

Invalid records are now stored in the SQLite `quarantine` table as well as `quarantine.json`. Each row includes the source hash, original row number, rejection reason and complete JSON payload. `sql/quarantine_summary.sql` produces counts by reason in `output/quarantine_summary.csv`. The bundled 341-event fixture yields 338 accepted rounds, one skipped exact duplicate and two quarantined records. Quarantine is rebuilt per snapshot; it is not a historical incident ledger.
