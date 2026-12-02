<p align="center">
  <img src="docs/cover.png" alt="VALORANT Round-Event Analytics - illustrated project cover" width="880">
</p>

# VALORANT Round-Event Analytics

Round-event validation, quarantine and SQL metrics using synthetic data.

[![Project checks](https://github.com/davidLfu/valorant-round-event-analytics/actions/workflows/checks.yml/badge.svg)](https://github.com/davidLfu/valorant-round-event-analytics/actions/workflows/checks.yml)

[Quick start](#run-the-example) · [Walkthrough](docs/walkthrough.md) · [PDF guide](docs/walkthrough.pdf) · [Code map](projects/valorant/README.md)

---

A duplicate round or an impossible winner can change an esports metric without making the final number look obviously wrong. This project focuses on catching those problems before calculating the statistics, and keeping enough evidence to explain what was excluded.

It uses **synthetic VALORANT-style events**, not real VCT results. The fixture deliberately contains invalid and repeated records so the expected behavior can be tested. Python validates the events, SQLite enforces their relationships, and SQL calculates attack-side win rates and first-kill conversion by map name.

### At a glance

| Source | Included example | Analysis focus |
| --- | --- | --- |
| Synthetic events | 16 fictional match-map combinations | Data quality and relational integrity |

**Saved fixture:** 341 records / 338 accepted / 1 duplicate / 2 rejected.

## Run the example

Open this repository folder in a terminal. Python 3.10+ is required; there are no extra packages or API keys to install.

```sh
python projects/valorant/pipeline.py
python projects/query_db.py valorant map_metrics
```

The first command builds the reports and database. The second prints the map metrics from SQL. This project has no Streamlit app; the reports and source files are the main way to inspect it.

Start in `projects/valorant/output/`:

1. Open `quality_report.json` for accepted, rejected and duplicate counts.
2. Open `quarantine.json` to see the rejected payloads and their reasons.
3. Open `map_metrics.csv` or `findings.md` for the results calculated from accepted rounds.

The saved fixture has 341 input records: 338 accepted rounds, one exact duplicate and two rejected records. The invalid examples are a winner that did not participate and a round number of zero. The accepted events span 16 fictional match-map combinations.

## How records are handled

A round is identified by `(match_id, map_number, round_number)`. An identical repeated payload is skipped and counted. A different payload for an already accepted key is quarantined as a conflict, with the first valid payload retained. The pipeline does not guess which conflicting outcome is an authoritative correction.

Validation also checks that the attacking and defending teams differ and that the winner belongs to that pair. A known first-kill team must participate; an unknown first kill is allowed. After validating individual rows, the pipeline checks that all rounds in a match-map agree on the map name and participant pair. Contradictory groups are quarantined rather than combined into an inconsistent map record.

Rejected records retain the original JSON, reason, input row number and source-file hash. That makes it possible to trace an exclusion back to a specific version of the input. Quarantine is rebuilt on each run; it is not a permanent incident history.

## Why the denominator matters

Attack-side win rate uses all accepted rounds. First-kill conversion uses only rounds where the first-kill team is known. If three rounds include one conversion, one failed conversion and one unknown first kill, the conversion rate is 1/2, not 1/3. An unknown observation is not a known failure.

If every first kill is unknown, the rate is null rather than zero. Tests include that kind of missing-data case because an ordinary complete fixture would not reveal the mistake.

The reported map rates describe generated events. They say nothing about real team performance or map balance. Likewise, a contiguous sequence of round numbers does not prove a complete match score, and the illustrative Wilson intervals do not account for dependence between rounds within a map.

## Read and test it

- [Walkthrough with a copied-input experiment](docs/walkthrough.md) / [PDF version](docs/walkthrough.pdf)
- [Code reading map and data model](projects/valorant/README.md)

Run `python -m unittest discover -s tests -v`. The seven tests cover duplicate conflicts, map consistency, participant constraints, quarantine lineage, missing-first-kill denominators and shared interval behavior. GitHub Actions rebuilds the fixture and runs the suite.

A useful extension would be an explicit correction/version policy or a permitted real-data adapter. Neither is implemented now. There is no live feed or Riot/GRID connection.

Developed with AI assistance as a student portfolio project. This is independent of Riot Games and uses generated cover artwork rather than an application screenshot.

---

**More projects:** [F1 Team & Session Explorer](https://github.com/davidLfu/f1-team-session-explorer) · [NFL Team & Game Explorer](https://github.com/davidLfu/nfl-team-game-explorer)
