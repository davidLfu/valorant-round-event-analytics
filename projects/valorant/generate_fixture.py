"""Generate fictional, regulation/overtime-shaped round fixtures, not VCT data."""

import json
import random
from pathlib import Path


def generate():
    rng = random.Random(2027)
    rows = []
    for match in range(16):
        score = dict(alpha=0, bravo=0)
        round_number = 0
        while max(score.values()) < 13 or abs(score["alpha"] - score["bravo"]) < 2:
            round_number += 1
            attack = (
                "alpha"
                if (round_number <= 12 or (round_number > 24 and round_number % 2 == 1))
                else "bravo"
            )
            defense = "bravo" if attack == "alpha" else "alpha"
            first = rng.choice([attack, defense])
            winner = (
                first
                if rng.random() < 0.68
                else (defense if first == attack else attack)
            )
            score[winner] += 1
            rows.append(
                dict(
                    match_id=f"demo-series-{match:02}",
                    map_number=1,
                    map_name=["Ascent", "Haven"][match % 2],
                    round_number=round_number,
                    attack_team=attack,
                    defense_team=defense,
                    first_kill_team=first,
                    winner_team=winner,
                )
            )
    rows.append(dict(rows[0]))
    rows.append(dict(rows[1], winner_team="unknown"))
    rows.append(dict(rows[2], round_number=0))
    return rows


if __name__ == "__main__":
    destination = Path(__file__).resolve().parent / "data/rounds.json"
    destination.write_text(json.dumps(generate(), indent=2), encoding="utf-8")
    print(f"Wrote {destination}")
