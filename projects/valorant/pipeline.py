"""Replay-safe batch round mart for a fictional VALORANT esports feed."""

import json
import hashlib
from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import audit, clean, wilson, write_csv
from warehouse import build, query

HERE = Path(__file__).resolve().parent
FIELDS = [
    "match_id",
    "map_number",
    "map_name",
    "round_number",
    "attack_team",
    "defense_team",
    "first_kill_team",
    "winner_team",
]


def validate(row):
    """Return a rejection reason; an unknown first kill is allowed."""
    for field in ("match_id", "map_name", "attack_team", "defense_team"):
        if not isinstance(row.get(field), str) or not row[field].strip():
            return f"missing {field}"
    for field in ("map_number", "round_number"):
        if type(row.get(field)) is not int or row[field] <= 0:
            return f"invalid {field}"
    participants = (row["attack_team"], row["defense_team"])
    if participants[0] == participants[1]:
        return "teams must differ"
    if row.get("winner_team") not in participants:
        return "winner is not a participating team"
    if (
        row.get("first_kill_team") is not None
        and row["first_kill_team"] not in participants
    ):
        return "first kill team is not a participating team"
    return None


def run(source=None, output=None):
    """Clean the event fixture, check map consistency and rebuild the reports."""
    source = Path(source) if source else HERE / "data/rounds.json"
    output = Path(output) if output else HERE / "output"
    output.mkdir(parents=True, exist_ok=True)
    rows = json.loads(source.read_text(encoding="utf-8"))
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    # Keep original positions even when rows move from accepted to quarantine.
    source_row_numbers = {id(row): row_number for row_number, row in enumerate(rows, 1)}
    accepted, rejected, duplicates = clean(
        rows, ("match_id", "map_number", "round_number"), validate
    )
    # Row validation is not enough: every round must describe the same map
    # and participant pair as the other rounds with this match/map key.
    rounds_by_map = defaultdict(list)
    for row in accepted:
        rounds_by_map[(row["match_id"], row["map_number"])].append(row)
    map_rows, round_facts, map_health = [], [], []
    for (match_id, map_number), map_rounds in sorted(rounds_by_map.items()):
        first_round = min(map_rounds, key=lambda record: record["round_number"])
        participants = {first_round["attack_team"], first_round["defense_team"]}
        consistent = all(
            record["map_name"] == first_round["map_name"]
            and {record["attack_team"], record["defense_team"]} == participants
            for record in map_rounds
        )
        # Reject the whole contradictory group rather than inventing a map identity.
        if not consistent:
            for row in map_rounds:
                rejected.append(
                    dict(
                        row_number=source_row_numbers[id(row)],
                        reason="inconsistent map dimension",
                        record=row,
                    )
                )
            continue
        # Contiguous observed rounds do not prove the match has finished.
        sequence = sorted(record["round_number"] for record in map_rounds)
        map_health.append(
            dict(
                match_id=match_id,
                map_number=map_number,
                observed_rounds=len(map_rounds),
                contiguous_from_one=sequence == list(range(1, max(sequence) + 1)),
            )
        )
        map_rows.append(
            dict(
                match_id=match_id,
                map_number=map_number,
                map_name=first_round["map_name"],
                team_a=sorted(participants)[0],
                team_b=sorted(participants)[1],
            )
        )
        round_facts.extend(map_rounds)
    write_csv(
        output / "dim_maps.csv",
        map_rows,
        ["match_id", "map_number", "map_name", "team_a", "team_b"],
    )
    write_csv(
        output / "fact_rounds.csv",
        [
            {field: record.get(field) for field in FIELDS if field != "map_name"}
            for record in round_facts
        ],
        [field for field in FIELDS if field != "map_name"],
    )
    write_csv(
        output / "map_health.csv",
        map_health,
        ["match_id", "map_number", "observed_rounds", "contiguous_from_one"],
    )
    # Prepare each table separately so its rows are easy to inspect in a debugger.
    quarantine_rows = []
    for quarantine_id, record in enumerate(rejected, 1):
        quarantine_rows.append(
            {
                "quarantine_id": quarantine_id,
                "source_sha256": source_hash,
                "row_number": record["row_number"],
                "reason": record["reason"],
                "record_json": json.dumps(record["record"], sort_keys=True),
            }
        )

    team_names = set()
    map_participants = []
    for map_record in map_rows:
        for field in ("team_a", "team_b"):
            team = map_record[field]
            team_names.add(team)
            map_participants.append(
                {
                    "match_id": map_record["match_id"],
                    "map_number": map_record["map_number"],
                    "team": team,
                }
            )
    team_rows = [{"team": team} for team in sorted(team_names)]

    round_columns = [field for field in FIELDS if field != "map_name"]
    database_rounds = []
    for record in round_facts:
        database_row = record.copy()
        # Missing first-kill information becomes SQL NULL, not a made-up team.
        database_row["first_kill_team"] = record.get("first_kill_team")
        database_rounds.append(database_row)

    # Each entry names a table, its columns and its prepared rows.
    # Parents precede round facts so foreign-key references already exist.
    tables = [
        (
            "quarantine",
            ["quarantine_id", "source_sha256", "row_number", "reason", "record_json"],
            quarantine_rows,
        ),
        ("dim_teams", ["team"], team_rows),
        ("dim_maps", ["match_id", "map_number", "map_name"], map_rows),
        ("map_teams", ["match_id", "map_number", "team"], map_participants),
        ("fact_rounds", round_columns, database_rounds),
    ]
    database = build(HERE, output, tables)
    # SQL excludes unknown first kills from the conversion denominator.
    summary = query(database, HERE / "sql/map_metrics.sql")
    query(
        database, HERE / "sql/quarantine_summary.sql", output / "quarantine_summary.csv"
    )
    for metric in summary:
        metric["wilson_low"], metric["wilson_high"] = wilson(
            metric["first_kill_conversions"], metric["known_first_kill_rounds"]
        )
    write_csv(
        output / "map_metrics.csv",
        summary,
        [
            "map_name",
            "rounds",
            "attack_wins",
            "attack_win_rate",
            "known_first_kill_rounds",
            "first_kill_conversions",
            "first_kill_conversion_rate",
            "wilson_low",
            "wilson_high",
        ],
    )
    report = audit(output, source, rows, round_facts, rejected, duplicates)
    lines = [
        "# VALORANT round-event mart — SYNTHETIC DEMO",
        "",
        "Fictional teams and generated events. These are not VCT results or official Riot/GRID records.",
        "",
        "| Map | Rounds | Attack win rate | First-kill conversion |",
        "| --- | --- | --- | --- |",
    ]
    for record in summary:
        lines.append(
            f'| {record["map_name"]} | {record["rounds"]} | {record["attack_win_rate"]} | {record["first_kill_conversion_rate"]} |'
        )
    lines += [
        "",
        "Conversion denominator excludes rounds with no known first kill. Rounds within a map are dependent; binomial intervals are illustrative. Map-health flags detect gaps but do not certify a complete final score. No claim about real teams, map balance, or causal effects is supported.",
    ]
    (output / "findings.md").write_text("\n".join(lines), encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
