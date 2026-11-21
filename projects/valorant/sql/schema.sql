CREATE TABLE dim_teams (team TEXT PRIMARY KEY NOT NULL CHECK (length(team) > 0));
CREATE TABLE dim_maps (
    match_id TEXT NOT NULL,
    map_number INTEGER NOT NULL CHECK (map_number > 0),
    map_name TEXT NOT NULL,
    PRIMARY KEY (match_id, map_number)
);
-- Participation enables composite foreign keys to reject nonparticipants.
CREATE TABLE map_teams (
    match_id TEXT NOT NULL,
    map_number INTEGER NOT NULL,
    team TEXT NOT NULL REFERENCES dim_teams(team),
    PRIMARY KEY (match_id, map_number, team),
    FOREIGN KEY (match_id, map_number) REFERENCES dim_maps(match_id, map_number)
);
CREATE TABLE fact_rounds (
    match_id TEXT NOT NULL,
    map_number INTEGER NOT NULL,
    round_number INTEGER NOT NULL CHECK (round_number > 0),
    attack_team TEXT NOT NULL,
    defense_team TEXT NOT NULL,
    first_kill_team TEXT,
    winner_team TEXT NOT NULL,
    PRIMARY KEY (match_id, map_number, round_number),
    CHECK (attack_team <> defense_team),
    FOREIGN KEY (match_id, map_number, attack_team) REFERENCES map_teams(match_id, map_number, team),
    FOREIGN KEY (match_id, map_number, defense_team) REFERENCES map_teams(match_id, map_number, team),
    FOREIGN KEY (match_id, map_number, winner_team) REFERENCES map_teams(match_id, map_number, team),
    FOREIGN KEY (match_id, map_number, first_kill_team) REFERENCES map_teams(match_id, map_number, team)
);
CREATE INDEX idx_maps_name ON dim_maps(map_name);
-- Rebuilt per input snapshot; rejected payloads deliberately have no fact FK.
CREATE TABLE quarantine (
 quarantine_id INTEGER PRIMARY KEY,
 source_sha256 TEXT NOT NULL,
 row_number INTEGER,
 reason TEXT NOT NULL,
 record_json TEXT NOT NULL
);
CREATE INDEX idx_quarantine_reason ON quarantine(reason);
