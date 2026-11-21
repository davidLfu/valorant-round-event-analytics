WITH counts AS (
    SELECT m.map_name, COUNT(*) AS rounds,
           SUM(CASE WHEN r.winner_team = r.attack_team THEN 1 ELSE 0 END) AS attack_wins,
           COUNT(r.first_kill_team) AS known_first_kill_rounds,
           SUM(CASE WHEN r.winner_team = r.first_kill_team THEN 1 ELSE 0 END) AS first_kill_conversions
    FROM dim_maps m JOIN fact_rounds r USING (match_id, map_number)
    GROUP BY m.map_name
)
SELECT map_name, rounds, attack_wins,
       ROUND(1.0 * attack_wins / rounds, 4) AS attack_win_rate,
       known_first_kill_rounds, first_kill_conversions,
       ROUND(1.0 * first_kill_conversions / NULLIF(known_first_kill_rounds, 0), 4)
           AS first_kill_conversion_rate
FROM counts ORDER BY map_name;
