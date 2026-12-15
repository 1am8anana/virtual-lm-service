PRAGMA foreign_keys = OFF;

BEGIN;

CREATE TABLE steering_run_that_may_stop (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_name TEXT NOT NULL UNIQUE REFERENCES service (name) ON DELETE CASCADE,
    state TEXT NOT NULL CHECK (state IN ('waiting', 'running', 'ended')),
    ending TEXT CHECK (ending IN ('nothing_to_do', 'all_passed', 'round_limit_reached', 'no_improvement', 'stopped', 'failed')),
    failed_because TEXT,
    pass_criteria TEXT NOT NULL CHECK (pass_criteria IN ('exact_match', 'review')),
    round_limit INTEGER NOT NULL,
    knowledge TEXT,
    review_standard_used TEXT,
    starting_instruction TEXT,
    starting_written_by TEXT CHECK (starting_written_by IN ('user', 'steering')),
    kept_round INTEGER,
    started_at TEXT NOT NULL
);

INSERT INTO steering_run_that_may_stop (
    id, service_name, state, ending, failed_because, pass_criteria, round_limit, knowledge,
    review_standard_used, starting_instruction, starting_written_by, kept_round, started_at
)
SELECT
    id, service_name, state, ending, failed_because, pass_criteria, round_limit, knowledge,
    review_standard_used, starting_instruction, starting_written_by, kept_round, started_at
FROM steering_run;

UPDATE sqlite_sequence
SET seq = (SELECT seq FROM sqlite_sequence WHERE name = 'steering_run')
WHERE name = 'steering_run_that_may_stop'
AND EXISTS (SELECT 1 FROM sqlite_sequence WHERE name = 'steering_run');

DROP TABLE steering_run;

ALTER TABLE steering_run_that_may_stop RENAME TO steering_run;

COMMIT;

PRAGMA foreign_keys = ON;
