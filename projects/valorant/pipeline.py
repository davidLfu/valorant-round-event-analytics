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
FIELDS = ["match_id", "map_number", "map_name", "round_number", "attack_team", "defense_team", "first_kill_team", "winner_team"]


def validate(row):
    for field in ("match_id", "map_name", "attack_team", "defense_team"):
        if not isinstance(row.get(field), str) or not row[field].strip():
            return f"missing {field}"
    for field in ("map_number", "round_number"):
        if type(row.get(field)) is not int or row[field] <= 0:
            return f"invalid {field}"
    teams = (row["attack_team"], row["defense_team"])
    if teams[0] == teams[1]:
        return "teams must differ"
    if row.get("winner_team") not in teams:
        return "winner is not a participating team"
    if row.get("first_kill_team") is not None and row["first_kill_team"] not in teams:
        return "first kill team is not a participating team"
    return None


def run(source=None, output=None):
    source = Path(source) if source else HERE / "data/rounds.json"
    output = Path(output) if output else HERE / "output"
    output.mkdir(parents=True, exist_ok=True)
    rows = json.loads(source.read_text(encoding="utf-8"))
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    source_numbers = {id(row): number for number,row in enumerate(rows,1)}
    accepted, rejected, duplicates = clean(rows, ("match_id", "map_number", "round_number"), validate)
    grouped = defaultdict(list)
    for row in accepted:
        grouped[(row["match_id"], row["map_number"])].append(row)
    map_rows, facts, health = [], [], []
    for (match, number), rounds in sorted(grouped.items()):
        first = min(rounds, key=lambda r: r["round_number"])
        teams = {first["attack_team"], first["defense_team"]}
        consistent = all(r["map_name"] == first["map_name"] and {r["attack_team"], r["defense_team"]} == teams for r in rounds)
        if not consistent:
            for row in rounds:
                rejected.append(dict(row_number=source_numbers[id(row)], reason="inconsistent map dimension", record=row))
            continue
        sequence = sorted(r["round_number"] for r in rounds)
        health.append(dict(match_id=match, map_number=number, observed_rounds=len(rounds),
                           contiguous_from_one=sequence == list(range(1, max(sequence) + 1))))
        map_rows.append(dict(match_id=match, map_number=number, map_name=first["map_name"],
                             team_a=sorted(teams)[0], team_b=sorted(teams)[1]))
        facts.extend(rounds)
    write_csv(output / "dim_maps.csv", map_rows, ["match_id", "map_number", "map_name", "team_a", "team_b"])
    write_csv(output / "fact_rounds.csv", [{k: r.get(k) for k in FIELDS if k != "map_name"} for r in facts], [k for k in FIELDS if k != "map_name"])
    write_csv(output / "map_health.csv", health, ["match_id", "map_number", "observed_rounds", "contiguous_from_one"])
    database = build(HERE, output, [
        ("quarantine", ["quarantine_id","source_sha256","row_number","reason","record_json"],
         [dict(quarantine_id=i,source_sha256=source_hash,row_number=r["row_number"],reason=r["reason"],record_json=json.dumps(r["record"],sort_keys=True)) for i,r in enumerate(rejected,1)]),
        ("dim_teams", ["team"], [dict(team=t) for t in sorted({r[k] for r in map_rows for k in ("team_a", "team_b")})]),
        ("dim_maps", ["match_id", "map_number", "map_name"], map_rows),
        ("map_teams", ["match_id", "map_number", "team"],
         [dict(match_id=r["match_id"], map_number=r["map_number"], team=r[k]) for r in map_rows for k in ("team_a", "team_b")]),
        ("fact_rounds", [k for k in FIELDS if k != "map_name"], [{**r, "first_kill_team": r.get("first_kill_team")} for r in facts]),
    ])
    summary = query(database, HERE / "sql/map_metrics.sql")
    query(database, HERE / "sql/quarantine_summary.sql", output / "quarantine_summary.csv")
    for metric in summary:
        metric["wilson_low"], metric["wilson_high"] = wilson(metric["first_kill_conversions"], metric["known_first_kill_rounds"])
    write_csv(output / "map_metrics.csv", summary, ["map_name", "rounds", "attack_wins", "attack_win_rate", "known_first_kill_rounds", "first_kill_conversions", "first_kill_conversion_rate", "wilson_low", "wilson_high"])
    report = audit(output, source, rows, facts, rejected, duplicates)
    lines = ["# VALORANT round-event mart — SYNTHETIC DEMO", "", "Fictional teams and generated events. These are not VCT results or official Riot/GRID records.",
             "", "| Map | Rounds | Attack win rate | First-kill conversion |", "| --- | --- | --- | --- |"]
    for r in summary:
        lines.append(f'| {r["map_name"]} | {r["rounds"]} | {r["attack_win_rate"]} | {r["first_kill_conversion_rate"]} |')
    lines += ["", "Conversion denominator excludes rounds with no known first kill. Rounds within a map are dependent; binomial intervals are illustrative. Map-health flags detect gaps but do not certify a complete final score. No claim about real teams, map balance, or causal effects is supported."]
    (output / "findings.md").write_text("\n".join(lines), encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
