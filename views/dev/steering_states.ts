import type { Refused } from "../src/shared/refusal.ts";
import type { Polled, Report } from "../src/steering-progress/report.ts";
import type { Step } from "./states.ts";

export type SteeringState = {
  id: string;
  title: string;
  drawn: boolean;
  heights: Record<number, number>;
  answer: Report | Refused | null;
  polls: Polled[];
  steps: Step[];
  howTo: string;
};

const NOT_GOING = { round: null, step: null, batches_done: 0, batches_total: 0 };

const TRIAGE: Report = {
  name: "ticket-triage@helpdesk.3.0",
  run_id: 12,
  state: "running",
  ending: null,
  failed_because: null,
  pass_criteria: "exact_match",
  round_limit: 3,
  challenges: 5,
  starts_from_an_instruction: true,
  now: { phase: "checking_the_current_instruction", ...NOT_GOING },
  baseline: null,
  rounds: [],
  rounds_used: 0,
  best_round: null,
  kept_round: null,
  challenges_the_standard_did_not_cover: 0,
};

function rounds(passed: (number | null)[], total: number, stepNow = 5) {
  return passed.map((count, index) => ({
    number: index + 1,
    step: count === null ? stepNow : 5,
    passed: count,
    total: count === null ? null : total,
  }));
}

function inARound(base: Report, passed: (number | null)[], step: number, changes: Partial<Report> = {}): Report {
  return {
    ...base,
    now: { phase: "in_a_round", round: passed.length, step, batches_done: 0, batches_total: 0 },
    rounds: rounds(passed, base.challenges, step),
    rounds_used: passed.length,
    ...changes,
  };
}

function ended(base: Report, ending: Report["ending"], passed: number[], changes: Partial<Report> = {}): Report {
  return {
    ...base,
    state: "ended",
    ending,
    now: { phase: "ended", ...NOT_GOING },
    rounds: rounds(passed, base.challenges),
    rounds_used: passed.length,
    ...changes,
  };
}

const WITH_BASELINE: Report = { ...TRIAGE, baseline: { passed: 2, total: 5 } };

const SUMMARY: Report = {
  ...TRIAGE,
  name: "ticket-summary@helpdesk.1.0",
  run_id: 13,
  pass_criteria: "review",
  round_limit: 5,
  challenges: 4,
  now: { phase: "writing_the_review_standard", ...NOT_GOING },
};

const INVOICE: Report = {
  ...TRIAGE,
  name: "invoice-extract@finance.2.0",
  run_id: 14,
  pass_criteria: "review",
  round_limit: 10,
  challenges: 100,
  baseline: { passed: 55, total: 100 },
};

const AT_SCALE = inARound(INVOICE, [68, 77, 74, null], 4, {
  now: { phase: "in_a_round", round: 4, step: 4, batches_done: 3, batches_total: 4 },
  best_round: 2,
  challenges_the_standard_did_not_cover: 3,
});

const LONG_RUN = inARound(
  { ...INVOICE, round_limit: 30 },
  [68, 77, 74, 79, 81, 80, 84, 83, 86, 85, 88, 87, 90, 89, 91, 90, 92, 91, null],
  4,
  {
    now: { phase: "in_a_round", round: 19, step: 4, batches_done: 1, batches_total: 2 },
    best_round: 17,
    challenges_the_standard_did_not_cover: 5,
  },
);

const RUNNING_SMALL = inARound(WITH_BASELINE, [3, null], 3, { best_round: 1 });
const ALL_PASSED = ended(WITH_BASELINE, "all_passed", [3, 4, 5], { best_round: 3, kept_round: 3 });
const LIMIT_REACHED = ended(WITH_BASELINE, "round_limit_reached", [3, 4, 4], { best_round: 2, kept_round: 2 });
const NOTHING_TO_DO = ended({ ...TRIAGE, baseline: { passed: 5, total: 5 } }, "nothing_to_do", []);
const NO_IMPROVEMENT = ended({ ...TRIAGE, baseline: { passed: 3, total: 5 } }, "no_improvement", [2, 3, 3]);
const FAILED: Report = {
  ...ended(WITH_BASELINE, "failed", [3]),
  rounds: rounds([3, null], 5, 3),
  rounds_used: 2,
  failed_because: "The worker could not be reached. Connection refused",
};
const STOPPED: Report = {
  ...ended(WITH_BASELINE, "stopped", [3, 4], { best_round: 2, kept_round: 2 }),
  rounds: rounds([3, 4, null], 5, 1),
  rounds_used: 3,
};
const STOPPED_EARLY: Report = { ...ended(WITH_BASELINE, "stopped", []), rounds: rounds([null], 5, 3), rounds_used: 1 };
const WAITING: Report = { ...TRIAGE, state: "waiting", now: { phase: "waiting", ...NOT_GOING } };

const NO_SUCH_SERVICE: Refused = {
  refused: true,
  check: "service_lacks_something",
  what: "`ticket-triage@helpdesk.3.0` has no challenges.",
  why: "Prompt-steering tests every instruction on the challenges.",
  next_step: "Import challenges first, then start prompt-steering again.",
};

const A_WHOLE_RUN: Report[] = [
  WAITING,
  TRIAGE,
  inARound(WITH_BASELINE, [null], 1),
  inARound(WITH_BASELINE, [null], 3),
  inARound(WITH_BASELINE, [null], 5),
  inARound(WITH_BASELINE, [3, null], 2, { best_round: 1 }),
  inARound(WITH_BASELINE, [3, null], 4, { best_round: 1 }),
  inARound(WITH_BASELINE, [3, 4, null], 1, { best_round: 2 }),
  inARound(WITH_BASELINE, [3, 4, null], 3, { best_round: 2 }),
  ALL_PASSED,
];

function shown(id: string, title: string, report: Report | null, heights: Record<number, number>, changes: Partial<SteeringState> = {}): SteeringState {
  return { id, title, drawn: true, heights, answer: report, polls: report === null ? [] : [report], steps: [], howTo: "", ...changes };
}

export const STEERING_STATES: SteeringState[] = [
  shown("1", "Loading", null, { 720: 431 }),
  shown("2", "Writing the review standard", SUMMARY, { 720: 358 }),
  shown("3", "Checking the current instruction", TRIAGE, { 720: 358 }),
  shown("4", "Running, small", RUNNING_SMALL, { 720: 517 }),
  shown("5", "Running, at scale", AT_SCALE, { 720: 567, 320: 670 }),
  shown("5b", "Running, a long run", LONG_RUN, { 720: 567 }),
  shown("6", "Waiting", WAITING, { 720: 358 }),
  shown("7", "Finished, all passed", ALL_PASSED, { 720: 544 }),
  shown("8", "Finished, limit reached", LIMIT_REACHED, { 720: 564, 320: 695 }),
  shown("9", "Finished, nothing to do", NOTHING_TO_DO, { 720: 377 }),
  shown("10", "Finished, no improvement", NO_IMPROVEMENT, { 720: 564 }),
  shown("11", "Failed", FAILED, { 720: 397 }),
  shown("12", "Replaced", LIMIT_REACHED, { 720: 584 }, {
    polls: [{ name: LIMIT_REACHED.name, run_id: LIMIT_REACHED.run_id, state: "replaced", replaced_because: "a_newer_run" }],
  }),
  shown("live", "Not drawn: a whole run, one step at every poll", WAITING, {}, {
    drawn: false,
    polls: A_WHOLE_RUN,
    howTo: "Wait. The view asks the server every 5 seconds, and the run moves one step each time.",
  }),
  shown("short-run", "Not drawn: a run that ends at the second poll", inARound(WITH_BASELINE, [3, 4, null], 5, { best_round: 2 }), {}, {
    drawn: false,
    polls: [inARound(WITH_BASELINE, [3, 4, null], 5, { best_round: 2 }), ALL_PASSED],
    howTo: "Wait 5 seconds.",
  }),
  shown("round-1", "Not drawn: in round 1, with a baseline", inARound(WITH_BASELINE, [null], 2), {}, { drawn: false }),
  shown("no-baseline", "Not drawn: a draft with no instruction, round 2", inARound({ ...TRIAGE, starts_from_an_instruction: false }, [3, null], 1, { best_round: 1 }), {}, {
    drawn: false,
  }),
  shown("challenges-changed", "Not drawn: the challenges were changed", RUNNING_SMALL, {}, {
    drawn: false,
    polls: [{ name: RUNNING_SMALL.name, run_id: RUNNING_SMALL.run_id, state: "replaced", replaced_because: "the_challenges_changed" }],
  }),
  shown("stopped", "Not drawn: stopped, and the best finished round is kept", STOPPED, {}, { drawn: false }),
  shown("stopped-early", "Not drawn: stopped before a round had finished", STOPPED_EARLY, {}, { drawn: false }),
  shown("not-started", "Not drawn, and open: steering itself is refused", null, {}, { drawn: false, answer: NO_SUCH_SERVICE }),
];
