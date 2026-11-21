# VALORANT Round-Event Analytics
## 1. This project is about unreliable input

An esports metric can look reasonable even when its source events are wrong. Counting the same round twice changes a win rate. Accepting a winner that did not play the map can create a meaningless result. Treating a missing first kill as a failed conversion silently changes the denominator.

This project uses a small, repeatable set of synthetic VALORANT-style events to make those problems visible. The goal is to show how a pipeline decides what it can use, what it should reject and what evidence it should preserve when something goes wrong.

The saved fixture contains 341 records. The pipeline accepts 338 rounds, skips one exact duplicate and quarantines two invalid records. Those accepted rounds describe 16 fictional match-map combinations. The two built-in invalid examples are a winner outside the participating teams and a round number of zero.

### Why synthetic data fits this question

Synthetic events let the input contain known errors with known expected outcomes. That makes it possible to test whether the pipeline detects the intended problems. It does not establish how often those problems occur in a real esports feed.

There is no Riot/GRID integration, live event stream or real VCT result in this repository. The map names make the example familiar, but the win rates cannot support claims about real teams or map balance. A future real-data adapter would need permission to use its source and a documented mapping into this event schema.

### The small analysis at the end

Once the events are cleaned and loaded into SQLite, SQL calculates attack-side win rate and first-kill conversion by map name. The analysis is intentionally small. The main work is preserving trustworthy round identities and making exclusions explainable.

This is a student portfolio project developed with AI assistance. It is most useful when you can point to a specific rejected input and show exactly why it did not enter a metric.

---
# Run it and inspect the evidence
## 2. Start with the included fixture

Open valorant-round-event-analytics in VS Code and open a terminal at the repository root. The pipeline needs Python 3.10 or later, with no extra packages or API keys.

```text
python projects/valorant/pipeline.py
python projects/query_db.py valorant map_metrics
```

The first command reads projects/valorant/data/rounds.json and rebuilds the output files. It prints a quality summary. The second runs the saved map_metrics.sql query against the resulting SQLite database and prints a CSV-style table.

There is no Streamlit app in this project. Open the source files and reports in VS Code. CSV files can also be opened in a spreadsheet, while warehouse.sqlite should be queried through Python or a SQLite viewer rather than read as plain text.

### Open these files in order

Start with projects/valorant/output/quality_report.json. Check that 341 input records reconcile to 338 accepted, one duplicate and two rejected. Next open quarantine.json and read the actual rejected payloads and reasons. Finally open map_metrics.csv or findings.md to see the statistics based on accepted rounds.

The other useful outputs are fact_rounds.csv, dim_maps.csv and map_health.csv. The first contains accepted round facts. The second lists each match-map and its teams. The third checks whether the observed round numbers start at one and have no gaps. A gap-free sequence does not prove the map ended there.

### Query quarantine without installing a database app

Type python in the terminal to open Python's interactive prompt. Then enter these lines; do not type the prompt's >>> characters:

```python
import sqlite3
db = sqlite3.connect("projects/valorant/output/warehouse.sqlite")
db.execute("SELECT reason, COUNT(*) FROM quarantine GROUP BY reason").fetchall()
db.close()
exit()
```

The query groups rejected records by reason. SQLite is included with Python, so you can inspect the underlying evidence without another dependency. If the database cannot be opened, run the pipeline first and check the terminal's working directory.

---
# Decide which event to keep
## 3. Identity comes before aggregation

Open projects/valorant/pipeline.py and read validate. Each record identifies a match, map number and round number, plus the map name, attacking team, defending team, winner and optional first-kill team. The combination (match_id, map_number, round_number) identifies one round. Round 5 alone is not unique across matches or maps.

validate requires nonempty identifiers, positive integer map and round numbers, two different participating teams and a winner among those teams. A known first-kill team must also participate. A missing first-kill team is allowed because absence of that observation does not necessarily invalidate the rest of the round.

### Three outcomes that should not be confused

projects/common.py contains clean. It validates each record before comparing its key with earlier accepted keys. If the key and entire payload match an accepted record, the new copy is an exact duplicate and is skipped. If the key matches but the content differs, the new record is quarantined as a conflict. If validation fails, the record is quarantined with that validation reason.

Suppose round 5 first arrives with alpha as winner. An identical copy should not count as another alpha win. A later record for round 5 with bravo as winner is a conflict. The pipeline keeps the first valid payload; it does not assume that the later record is an authoritative correction. That rule is simple and deterministic, but it cannot resolve real corrections without additional version or event-order information.

### A valid row can still belong to an inconsistent map

After row-level cleaning, pipeline.py groups rounds by match and map number. It checks that the map name and the unordered pair of teams agree across the group. Attack and defense can switch sides; the participant pair must stay the same.

If one round describes a different map name or participant pair, the group's accepted rows move to quarantine. The code avoids constructing a single map dimension from contradictory information. This is stricter than dropping just the suspicious row, and can exclude otherwise usable events. The reason is retained so that decision can be reviewed.

Every input must end up accounted for as accepted, rejected or an exact duplicate. This reconciliation catches records that accidentally disappear between processing steps.

---
# Load relationships and keep rejected records
## 4. Why SQL constraints are still useful

Python validation produces helpful reasons, but the database should not rely entirely on one function having run correctly. projects/valorant/sql/schema.sql adds another layer: primary keys prevent duplicate identities, checks reject invalid values, and foreign keys require the referenced parent records.

dim_teams contains team identifiers. dim_maps identifies a match and map number. map_teams links each map to its participants. fact_rounds holds the round outcomes. Composite foreign keys require the attack, defense, winner and any known first-kill team to participate in that specific map, rather than merely exist somewhere in the team table.

For example, a team might exist in the dataset because it played another match. A foreign key to dim_teams alone would not stop that team from being assigned as the winner of this map. Referencing map_teams makes the relationship more precise.

### Quarantine is part of the output

Each quarantined record stores its input row number, reason, original JSON payload and source-file SHA-256 hash. The row number tells you where to look; the hash identifies which version of the input file it came from. This is useful when two files have the same filename but different contents.

The database quarantine table and quarantine.json give two ways to inspect the same rejected records. The payload is preserved instead of silently discarded or rewritten. Correcting a row should be a separate, reviewable decision.

### What happens on a rerun?

projects/warehouse.py loads a staging database, commits the records and checks foreign keys before replacing warehouse.sqlite. A failed database load preserves the previous database. It is a full rebuild, not an append operation, so rerunning the same input does not accumulate duplicate rounds.

Quarantine is also rebuilt for that input. It is not a permanent history of every incident across runs. CSVs and the database are written at different stages rather than published as one atomic bundle, so an interrupted run can leave mixed report versions. Rerun successfully before treating the whole output directory as consistent.

There is no automatic repair, correction replay or production monitoring service. The implementation gives you evidence to investigate; it does not decide what the source should have said.

---
# Calculate rates with the right denominator
## 5. Two metrics, two different questions

Open projects/valorant/sql/map_metrics.sql. It joins accepted rounds to their map names and groups across match-map instances with the same name. A map-name summary combines multiple fictional maps; it is not the scoreline of one match.

Attack-side win rate is the number of accepted rounds won by the attacking team divided by all accepted rounds. In the saved fixture, Ascent has 79 attacking wins in 170 rounds, or 46.47%. Haven has 84 in 168, or 50.00%. These are fixture outputs used to check the pipeline, not findings about competitive VALORANT.

### First-kill conversion excludes unknown first kills

First-kill conversion asks: among rounds where the first-kill team is known, how often did that team also win the round? The numerator counts known first-kill teams that match the winner. The denominator counts only rounds with a known first-kill team.

For an illustrative three-round example, suppose the first-kill team wins round 1, loses round 2, and is unknown in round 3. The conversion rate is 1 / 2 = 50%, not 1 / 3. Including the unknown round would treat missing information as a known failure.

SQL COUNT(first_kill_team) excludes nulls. If all first kills are unknown, the conversion rate is null rather than zero. Zero would mean known opportunities with no conversions; null means the rate cannot be calculated from the available observations.

The saved fixture produces 115 conversions in 170 known-first-kill Ascent rounds (67.65%) and 127 in 168 Haven rounds (75.60%). Tests also use specially constructed inputs with unknown first kills, because the ordinary fixture alone would not expose every denominator mistake.

### Uncertainty and completeness

The CSV includes Wilson intervals for conversion rates. They are illustrative binomial intervals. Rounds within a map share teams and match conditions, so treating all rounds as independent observations understates important structure. The intervals do not make this synthetic example evidence about real teams.

Likewise, map_health.csv checks whether observed rounds are contiguous from one. Rounds 1 through 8 can pass that check even if later rounds are absent. A complete scoring-state model would be needed to establish whether the map actually finished.

---
# Make a change and predict the result
## 6. A small experiment that exercises the design

Create a file named try_quality.py in the repository root with the following code, then run python try_quality.py. This changes a copy of the input and writes results to tmp, leaving the saved fixture intact.

```python
from pathlib import Path
import json
import sys

sys.path.insert(0, "projects")
from run_all import load

folder = Path("tmp/quality-experiment")
folder.mkdir(parents=True, exist_ok=True)
source = Path("projects/valorant/data/rounds.json")
rows = json.loads(source.read_text(encoding="utf-8"))
rows[0]["winner_team"] = "not-a-participant"
changed = folder / "rounds.json"
changed.write_text(json.dumps(rows), encoding="utf-8")
load("valorant").run(changed, folder / "output")
```

Open the experiment's quarantine.json and quality_report.json. Before looking, predict which validation rule should fail. The fixture also contains a later duplicate of the original first record. Because the modified early record is invalid, that later valid copy can now be accepted. This explains why changing one input can affect both rejection and duplicate counts.

### Read and test in this order

Read validate in pipeline.py, then clean in projects/common.py, then the map-group consistency checks back in pipeline.py. Next read sql/schema.sql for relationships and sql/map_metrics.sql for rates. generate_fixture.py explains how the fictional input is constructed with a fixed random seed and deliberate errors.

Run python -m unittest discover -s tests -v. The seven tests in this standalone repository cover participant relationships, quarantine lineage, unknown first-kill denominators, map inconsistency, duplicate conflicts and shared interval behavior. GitHub Actions rebuilds the saved fixture and runs those checks.

When explaining the project, walk through one invalid payload and one duplicate. Show where the rejection reason is stored and how an unknown first kill changes the denominator. A useful next extension would be a documented correction/version policy. Adding more synthetic records alone would not solve the ambiguity of two conflicting outcomes for the same round.
