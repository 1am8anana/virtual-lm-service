CREATE TABLE IF NOT EXISTS service (
    name TEXT PRIMARY KEY,
    description TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('drafted', 'released', 'retired')),
    request_schema TEXT NOT NULL,
    response_schema TEXT NOT NULL,
    instruction TEXT,
    instruction_written_by TEXT CHECK (instruction_written_by IN ('user', 'steering')),
    review_standard TEXT,
    review_standard_written_by TEXT CHECK (review_standard_written_by IN ('chat_side', 'trainer')),
    created_by TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS proposal (
    id INTEGER PRIMARY KEY,
    service_name TEXT NOT NULL,
    description TEXT NOT NULL,
    request_schema TEXT NOT NULL,
    response_schema TEXT NOT NULL,
    unsaved_edits TEXT,
    state TEXT NOT NULL CHECK (state IN ('open', 'saved', 'replaced'))
);

CREATE UNIQUE INDEX IF NOT EXISTS one_open_proposal_for_each_name
    ON proposal (service_name) WHERE state = 'open';

CREATE TABLE IF NOT EXISTS challenge (
    id INTEGER PRIMARY KEY,
    service_name TEXT NOT NULL REFERENCES service (name) ON DELETE CASCADE,
    number INTEGER NOT NULL,
    input TEXT NOT NULL,
    expected_output TEXT NOT NULL,
    UNIQUE (service_name, number)
);

CREATE TABLE IF NOT EXISTS steering_run (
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

CREATE TABLE IF NOT EXISTS round (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES steering_run (id) ON DELETE CASCADE,
    number INTEGER NOT NULL,
    instruction TEXT,
    diagnosis TEXT,
    step INTEGER NOT NULL CHECK (step BETWEEN 1 AND 5),
    UNIQUE (run_id, number)
);

CREATE TABLE IF NOT EXISTS validation (
    id INTEGER PRIMARY KEY,
    report_of_service TEXT UNIQUE REFERENCES service (name) ON DELETE CASCADE,
    baseline_of_run INTEGER UNIQUE REFERENCES steering_run (id) ON DELETE CASCADE,
    validation_of_round INTEGER UNIQUE REFERENCES round (id) ON DELETE CASCADE,
    state TEXT NOT NULL CHECK (state IN ('running', 'finished', 'stopped')),
    pass_criteria TEXT NOT NULL CHECK (pass_criteria IN ('exact_match', 'review')),
    instruction_tested TEXT NOT NULL,
    review_standard_used TEXT,
    batches_done INTEGER NOT NULL DEFAULT 0,
    batches_total INTEGER NOT NULL DEFAULT 0,
    started_at TEXT NOT NULL,
    stopped_because TEXT,
    digest TEXT,
    CHECK (
        (report_of_service IS NOT NULL)
        + (baseline_of_run IS NOT NULL)
        + (validation_of_round IS NOT NULL) = 1
    )
);

CREATE TABLE IF NOT EXISTS result (
    validation_id INTEGER NOT NULL REFERENCES validation (id) ON DELETE CASCADE,
    challenge_id INTEGER NOT NULL REFERENCES challenge (id) ON DELETE CASCADE,
    answer TEXT,
    passed INTEGER NOT NULL CHECK (passed IN (0, 1)),
    why TEXT NOT NULL CHECK (why IN (
        'exact_match',
        'not_an_exact_match',
        'no_usable_answer',
        'reviewers_verdict',
        'earlier_verdict_kept',
        'review_could_not_be_completed'
    )),
    fields_that_differ TEXT NOT NULL,
    review_verdict TEXT CHECK (review_verdict IN ('pass', 'fail')),
    review_explanation TEXT,
    review_failed_fields TEXT,
    review_standard_gap TEXT,
    PRIMARY KEY (validation_id, challenge_id)
);
