import assert from "node:assert/strict";
import { test } from "node:test";

import {
  type Report,
  acrossThePlot,
  downThePlot,
  hasAChart,
  marksOnTheSide,
  roundToMark,
  roundToShow,
  roundsThatTie,
  roundsToLabel,
  theBaselineIsKept,
} from "../src/steering-progress/report.ts";
import * as words from "../src/steering-progress/words.ts";

function run(changes: Partial<Report> = {}): Report {
  return {
    name: "ticket-triage@helpdesk.3.0",
    run_id: 4,
    state: "running",
    ending: null,
    failed_because: null,
    pass_criteria: "exact_match",
    round_limit: 3,
    challenges: 5,
    starts_from_an_instruction: true,
    now: { phase: "in_a_round", round: 2, step: 3, batches_done: 0, batches_total: 0 },
    baseline: { passed: 2, total: 5 },
    rounds: [
      { number: 1, step: 5, passed: 3, total: 5 },
      { number: 2, step: 3, passed: null, total: null },
    ],
    rounds_used: 2,
    best_round: 1,
    kept_round: null,
    challenges_the_standard_did_not_cover: 0,
    ...changes,
  };
}

function ended(ending: Report["ending"], passed: number[], changes: Partial<Report> = {}): Report {
  return run({
    state: "ended",
    ending,
    now: { phase: "ended", round: null, step: null, batches_done: 0, batches_total: 0 },
    rounds: passed.map((count, index) => ({ number: index + 1, step: 5, passed: count, total: 5 })),
    rounds_used: passed.length,
    ...changes,
  });
}

test("up to 12 rounds, every round is labelled", () => {
  assert.deepEqual(roundsToLabel(3), [1, 2, 3]);
  assert.deepEqual(roundsToLabel(12), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]);
});

test("above 12 rounds, the labels are the first, the limit, and the smallest step that gives 12 or fewer", () => {
  assert.deepEqual(roundsToLabel(30), [1, 5, 10, 15, 20, 25, 30]);
  assert.deepEqual(roundsToLabel(13), [1, 2, 4, 6, 8, 10, 12, 13]);
  assert.deepEqual(roundsToLabel(22), [1, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22]);
  assert.deepEqual(roundsToLabel(24), [1, 5, 10, 15, 20, 24]);
  assert.deepEqual(roundsToLabel(100), [1, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]);
  assert.ok(roundsToLabel(500).length <= 12);
});

test("the current round is marked on the axis only while every round is labelled", () => {
  assert.equal(roundToMark(run()), 2);
  assert.equal(roundToMark(run({ round_limit: 30 })), null);
  assert.equal(roundToMark(ended("all_passed", [3, 4, 5])), null);
});

test("a round sits between the first and the last place of the plot, and a count between the bottom and the top", () => {
  assert.equal(acrossThePlot(1, 3), 0);
  assert.equal(acrossThePlot(2, 3), 0.5);
  assert.equal(acrossThePlot(3, 3), 1);
  assert.equal(acrossThePlot(1, 1), 0);
  assert.equal(downThePlot(5, 5), 0);
  assert.equal(downThePlot(0, 5), 1);
  assert.ok(Math.abs(downThePlot(77, 100) - 0.23) < 1e-9);
});

test("the side of the chart has a middle mark only when the number of challenges is even", () => {
  assert.deepEqual(marksOnTheSide(100), [100, 50, 0]);
  assert.deepEqual(marksOnTheSide(5), [5, 0]);
});

test("the chart appears once a round has finished, and not for a failed run or one with nothing to do", () => {
  assert.ok(hasAChart(run()));
  assert.ok(!hasAChart(run({ rounds: [{ number: 1, step: 3, passed: null, total: null }] })));
  assert.ok(!hasAChart(ended("failed", [3])));
  assert.ok(!hasAChart(ended("nothing_to_do", [])));
  assert.ok(hasAChart(ended("no_improvement", [2, 3, 3], { baseline: { passed: 3, total: 5 } })));
});

test("a running chart shows the best round so far, a finished one the round that was kept", () => {
  assert.equal(roundToShow(run()), 1);
  assert.equal(roundToShow(ended("round_limit_reached", [3, 4, 4], { best_round: 2, kept_round: 2 })), 2);
  assert.equal(roundToShow(ended("no_improvement", [2, 3, 3], { best_round: null, kept_round: null })), null);
});

test("the settings line names the pass criteria, the round limit and the challenges", () => {
  assert.equal(words.settings(run()), "Pass criteria: exact match · Round limit 3 · 5 challenges");
  assert.equal(
    words.settings(run({ pass_criteria: "review", round_limit: 10, challenges: 100 })),
    "Pass criteria: review · Round limit 10 · 100 challenges",
  );
});

test("a round and its step are worded as in the mockup", () => {
  assert.equal(words.roundOf(run()), "Round 2 of 3");
  assert.equal(words.stepOf(3), "Step 3 of 5 · Worker answers every challenge");
  assert.equal(words.stepOf(4), "Step 4 of 5 · Results are judged and a digest is built");
});

test("review mode has its two lines", () => {
  const report = run({ now: { phase: "in_a_round", round: 4, step: 4, batches_done: 3, batches_total: 4 }, challenges_the_standard_did_not_cover: 3 });
  assert.equal(words.reviewers(report), "Reviewers: 3 of 4 batches done");
  assert.equal(words.notCovered(report), "So far, the review standard did not cover 3 cases.");
  assert.equal(words.notCovered({ ...report, state: "ended", challenges_the_standard_did_not_cover: 1 }), "The review standard did not cover 1 case.");
});

test("before a round has finished, the results are one sentence", () => {
  const before = { round: null, step: null, batches_done: 0, batches_total: 0 };
  const nothing = { baseline: null, rounds: [], rounds_used: 0, best_round: null };
  assert.equal(words.resultsInASentence(run({ ...nothing, state: "waiting", now: { phase: "waiting", ...before } })), "None yet.");
  assert.equal(
    words.resultsInASentence(run({ ...nothing, now: { phase: "writing_the_review_standard", ...before } })),
    "None yet. The baseline comes next, then round 1.",
  );
  assert.equal(
    words.resultsInASentence(run({ ...nothing, now: { phase: "checking_the_current_instruction", ...before } })),
    "None yet. Round 1 starts when the baseline is known.",
  );
  assert.equal(
    words.resultsInASentence(run({ rounds: [{ number: 1, step: 2, passed: null, total: null }], rounds_used: 1, best_round: null })),
    "Baseline: 2 of 5. No round has finished yet.",
  );
});

test("all passed", () => {
  const report = ended("all_passed", [3, 4, 5], { kept_round: 3, best_round: 3 });
  assert.deepEqual(words.outcome(report), {
    title: "All 5 challenges passed in round 3 of 3",
    text: "The draft now uses the instruction from round 3.",
  });
});

test("round limit reached, with a tie", () => {
  const report = ended("round_limit_reached", [3, 4, 4], { kept_round: 2, best_round: 2 });
  assert.deepEqual(roundsThatTie(report), [3]);
  assert.deepEqual(words.outcome(report), {
    title: "Round limit reached. The best instruction passed 4 of 5",
    text: "The draft keeps the instruction from round 2. Round 3 also passed 4 of 5, and on a tie the earlier one is kept.",
  });
});

test("round limit reached, with no tie", () => {
  const report = ended("round_limit_reached", [3, 4, 3], { kept_round: 2, best_round: 2 });
  assert.equal(words.outcome(report).text, "The draft keeps the instruction from round 2.");
});

test("nothing to do", () => {
  const report = ended("nothing_to_do", [], { baseline: { passed: 5, total: 5 }, best_round: null });
  assert.deepEqual(words.outcome(report), {
    title: "The current instruction already passes all 5 challenges",
    text: "Steering stopped after the baseline. Nothing was changed.",
  });
  assert.equal(words.resultsInASentence(report), "Baseline: 5 of 5. No rounds were run.");
});

test("no improvement keeps the baseline, and names the rounds that tie with it", () => {
  const report = ended("no_improvement", [2, 3, 3], { baseline: { passed: 3, total: 5 }, best_round: null });
  assert.ok(theBaselineIsKept(report));
  assert.deepEqual(roundsThatTie(report), [2, 3]);
  assert.deepEqual(words.outcome(report), {
    title: "No round did better than the instruction the draft already had",
    text: "The draft keeps that instruction, which passed 3 of 5. Rounds 2 and 3 also passed 3 of 5, and on a tie the earlier one is kept.",
  });
  assert.equal(words.keptTheBaseline({ passed: 3, total: 5 }), "Kept: the baseline, 3 of 5");
});

test("a failed run says where it stopped and why, in the words of the mockup", () => {
  const report = ended("failed", [3], {
    failed_because: "The worker could not be reached. Connection refused",
    rounds: [
      { number: 1, step: 5, passed: 3, total: 5 },
      { number: 2, step: 3, passed: null, total: null },
    ],
    rounds_used: 2,
  });
  assert.deepEqual(words.outcome(report), {
    title: "The run stopped in round 2: the worker could not be reached",
    text: "Nothing was changed. The draft keeps the instruction it already had. Try again later, or ask Claude what happened.",
  });
  assert.equal(words.resultsInASentence(report), "Baseline: 2 of 5. Round 1: 3 of 5. Neither changed the draft.");
});

test("a run that failed before round 1 says so", () => {
  const report = ended("failed", [], { failed_because: "The trainer could not write the review standard. It was cut off.", baseline: null });
  assert.equal(words.outcome(report).title, "The run stopped before round 1: the trainer could not write the review standard");
  assert.equal(words.resultsInASentence(report), "None yet.");
});

test("the legend names the best round while running and the kept round when finished", () => {
  assert.equal(words.bestSoFar(2, 77, 100), "Best so far: round 2, 77 of 100");
  assert.equal(words.kept(2, 4, 5), "Kept: round 2, 4 of 5");
  assert.equal(words.baselineOf({ passed: 55, total: 100 }), "Baseline: 55 of 100");
});

test("the chart is also said in words", () => {
  assert.equal(words.chartInWords(run()), "Challenges passed by round: baseline, 2 of 5; round 1, 3 of 5.");
});

test("a stopped run keeps the best finished round, and says where it was stopped", () => {
  const report = ended("stopped", [], {
    rounds: [
      { number: 1, step: 5, passed: 3, total: 5 },
      { number: 2, step: 5, passed: 4, total: 5 },
      { number: 3, step: 5, passed: 4, total: 5 },
      { number: 4, step: 1, passed: null, total: null },
    ],
    rounds_used: 4,
    kept_round: 2,
    best_round: 2,
  });
  assert.equal(words.ENDING_BADGE.stopped, "Stopped");
  assert.ok(hasAChart(report));
  assert.equal(roundToShow(report), 2);
  assert.ok(!theBaselineIsKept(report));
  assert.deepEqual(roundsThatTie(report), [3]);
  assert.deepEqual(words.outcome(report), {
    title: "Stopped in round 4. The best instruction passed 4 of 5",
    text: "The draft keeps the instruction from round 2. Round 3 also passed 4 of 5, and on a tie the earlier one is kept.",
  });
});

test("a stopped run with no round better than the baseline keeps the baseline", () => {
  const report = ended("stopped", [], {
    rounds: [
      { number: 1, step: 5, passed: 2, total: 5 },
      { number: 2, step: 3, passed: null, total: null },
    ],
    rounds_used: 2,
    best_round: null,
  });
  assert.ok(theBaselineIsKept(report));
  assert.deepEqual(words.outcome(report), {
    title: "Stopped in round 2. Nothing was changed",
    text: "The draft keeps the instruction it already had, which passed 2 of 5. Round 1 also passed 2 of 5, and on a tie the earlier one is kept.",
  });
});

test("a run that was stopped before a round had finished changed nothing", () => {
  const early = ended("stopped", [], { rounds: [{ number: 1, step: 1, passed: null, total: null }], rounds_used: 1 });
  assert.ok(!hasAChart(early));
  assert.equal(words.outcome(early).title, "Stopped in round 1. Nothing was changed");
  assert.equal(words.outcome(early).text, "The draft keeps the instruction it already had, which passed 2 of 5.");
  assert.equal(words.resultsInASentence(early), "Baseline: 2 of 5. It did not change the draft.");

  const whileWaiting = ended("stopped", [], { baseline: null });
  assert.deepEqual(words.outcome(whileWaiting), {
    title: "Stopped before round 1. Nothing was changed",
    text: "The draft is as it was before the run.",
  });
  assert.equal(words.resultsInASentence(whileWaiting), "None yet.");
});
