import { type Count, type Ending, type Report, type WhyReplaced, finishedRounds, roundsThatTie, whereItStopped, whyItStopped } from "./report.ts";

export const PROMPT_STEERING = "Prompt-steering";

export const RUNNING = "Running";
export const WAITING = "Waiting";
export const REPLACED = "Replaced";

export const ENDING_BADGE: Record<Ending, string> = {
  all_passed: "All passed",
  round_limit_reached: "Round limit reached",
  nothing_to_do: "Nothing to do",
  no_improvement: "No improvement",
  stopped: "Stopped",
  failed: "Failed",
};

export const STEP_NAMES = [
  "Trainer writes an instruction",
  "Instruction is set on the worker",
  "Worker answers every challenge",
  "Results are judged and a digest is built",
  "Trainer diagnoses from the digest",
];

export const BEFORE_ROUND_1 = "Before round 1";
export const WRITING_THE_REVIEW_STANDARD =
  "The trainer is writing the review standard. No review standard was saved for this service, so reviewers have nothing to judge by yet. It will be saved on the service.";
export const CHECKING_THE_CURRENT_INSTRUCTION =
  "Checking the instruction the draft already has. This is the baseline that every round is compared with. It is not a round.";
export const WAITING_FOR_THE_WORKER = "Waiting for the worker";
export const THE_WORKER_IS_BUSY =
  "The worker is busy with another run. This run starts when the worker is free. Nothing has been changed.";

export const RESULTS_SO_FAR = "Results so far";
export const RESULTS = "Results";
export const RESULTS_BEFORE_IT_STOPPED = "Results before it stopped";
export const NONE_YET = "None yet.";
export const THE_BASELINE_COMES_NEXT = "None yet. The baseline comes next, then round 1.";
export const ROUND_1_COMES_NEXT = "None yet. Round 1 comes next.";
export const ROUND_1_STARTS_WHEN = "None yet. Round 1 starts when the baseline is known.";

export const CHALLENGES_PASSED = "Challenges passed";
export const ROUND = "Round";

export const HINT_RUNNING = "This can take a few minutes. You can carry on in the chat and ask Claude about it later.";
export const HINT_WAITING = "You can carry on in the chat and ask Claude about it later.";
export const HINT_ENDED = "For each round’s instruction and diagnosis, ask Claude in the chat.";
export const HINT_NOTHING_TO_DO = "To see the current instruction, ask Claude in the chat.";
export const EXPLAIN_THIS_RESULT = "Explain this result";
export const NOT_STARTED = "Not started";

export const NOTHING_WAS_CHANGED = "Steering stopped after the baseline. Nothing was changed.";
export const NO_ROUND_DID_BETTER = "No round did better than the instruction the draft already had";
export const THE_DRAFT_IS_AS_IT_WAS = "The draft is as it was before the run.";
export const NOTHING_WAS_CHANGED_AFTER_A_FAILURE =
  "Nothing was changed. The draft keeps the instruction it already had. Try again later, or ask Claude what happened.";

export const NO_LONGER_UPDATES: Record<WhyReplaced, string> = {
  a_newer_run: "A newer run is below. This view no longer updates.",
  the_challenges_changed: "The challenges of this service were changed, so this run is no longer kept. This view no longer updates.",
  the_service_was_deleted: "This service was deleted. This view no longer updates.",
};

export const HINT_REPLACED: Record<WhyReplaced, string> = {
  a_newer_run: "Ask Claude about the newer run below.",
  the_challenges_changed: "Ask Claude about this service.",
  the_service_was_deleted: "Ask Claude about your services.",
};

function counted(count: number, word: string): string {
  return `${count} ${word}${count === 1 ? "" : "s"}`;
}

function listed(numbers: number[]): string {
  if (numbers.length <= 1) return numbers.join("");
  return `${numbers.slice(0, -1).join(", ")} and ${numbers[numbers.length - 1]}`;
}

function outOf(count: Count): string {
  return `${count.passed} of ${count.total}`;
}

export function settings(report: Report): string {
  const criteria = report.pass_criteria === "review" ? "review" : "exact match";
  return `Pass criteria: ${criteria} · Round limit ${report.round_limit} · ${counted(report.challenges, "challenge")}`;
}

export function roundOf(report: Report): string {
  return `Round ${report.now.round} of ${report.round_limit}`;
}

export function stepOf(step: number): string {
  return `Step ${step} of ${STEP_NAMES.length} · ${STEP_NAMES[step - 1]}`;
}

export function reviewers(report: Report): string {
  const batches = report.now.batches_total === 1 ? "batch" : "batches";
  return `Reviewers: ${report.now.batches_done} of ${report.now.batches_total} ${batches} done`;
}

export function notCovered(report: Report): string {
  const cases = counted(report.challenges_the_standard_did_not_cover, "case");
  if (report.state === "ended") return `The review standard did not cover ${cases}.`;
  return `So far, the review standard did not cover ${cases}.`;
}

export function baselineOf(count: Count): string {
  return `Baseline: ${outOf(count)}`;
}

export function bestSoFar(round: number, passed: number, total: number): string {
  return `Best so far: round ${round}, ${passed} of ${total}`;
}

export function kept(round: number, passed: number, total: number): string {
  return `Kept: round ${round}, ${passed} of ${total}`;
}

export function keptTheBaseline(count: Count): string {
  return `Kept: the baseline, ${outOf(count)}`;
}

function noneChangedTheDraft(results: number): string {
  if (results === 1) return "It did not change the draft.";
  if (results === 2) return "Neither changed the draft.";
  return "None of them changed the draft.";
}

export function resultsInASentence(report: Report): string {
  const phase = report.now.phase;
  if (phase === "waiting") return NONE_YET;
  if (phase === "writing_the_review_standard") {
    return report.starts_from_an_instruction ? THE_BASELINE_COMES_NEXT : ROUND_1_COMES_NEXT;
  }
  if (phase === "checking_the_current_instruction") return ROUND_1_STARTS_WHEN;
  const parts = finishedRounds(report).map((round) => `Round ${round.number}: ${round.passed} of ${report.challenges}.`);
  if (report.baseline !== null) parts.unshift(`${baselineOf(report.baseline)}.`);
  if (parts.length === 0) return NONE_YET;
  if (report.ending === "nothing_to_do") return `${parts.join(" ")} No rounds were run.`;
  if (report.ending === "failed" || report.ending === "stopped") return `${parts.join(" ")} ${noneChangedTheDraft(parts.length)}`;
  return `${parts.join(" ")} No round has finished yet.`;
}

function alsoPassed(rounds: number[], passed: number, total: number): string {
  if (rounds.length === 0) return "";
  const which = rounds.length === 1 ? `Round ${rounds[0]}` : `Rounds ${listed(rounds)}`;
  return ` ${which} also passed ${passed} of ${total}, and on a tie the earlier one is kept.`;
}

export function outcome(report: Report): { title: string; text: string } {
  const total = report.challenges;
  const finished = finishedRounds(report);
  const keptRound = finished.find((round) => round.number === report.kept_round);
  if (report.ending === "all_passed") {
    return {
      title: `All ${counted(total, "challenge")} passed in round ${report.kept_round} of ${report.round_limit}`,
      text: `The draft now uses the instruction from round ${report.kept_round}.`,
    };
  }
  if (report.ending === "round_limit_reached") {
    const passed = keptRound?.passed ?? 0;
    return {
      title: `Round limit reached. The best instruction passed ${passed} of ${total}`,
      text: `The draft keeps the instruction from round ${report.kept_round}.${alsoPassed(roundsThatTie(report), passed, total)}`,
    };
  }
  if (report.ending === "nothing_to_do") {
    return { title: `The current instruction already passes all ${counted(total, "challenge")}`, text: NOTHING_WAS_CHANGED };
  }
  if (report.ending === "no_improvement") {
    const passed = report.baseline?.passed ?? 0;
    return {
      title: NO_ROUND_DID_BETTER,
      text: `The draft keeps that instruction, which passed ${passed} of ${total}.${alsoPassed(roundsThatTie(report), passed, total)}`,
    };
  }
  if (report.ending === "stopped" && keptRound !== undefined) {
    return {
      title: `Stopped ${whereItStopped(report)}. The best instruction passed ${keptRound.passed} of ${total}`,
      text: `The draft keeps the instruction from round ${keptRound.number}.${alsoPassed(roundsThatTie(report), keptRound.passed, total)}`,
    };
  }
  if (report.ending === "stopped" && report.baseline !== null) {
    const passed = report.baseline.passed;
    return {
      title: `Stopped ${whereItStopped(report)}. Nothing was changed`,
      text: `The draft keeps the instruction it already had, which passed ${passed} of ${total}.${alsoPassed(roundsThatTie(report), passed, total)}`,
    };
  }
  if (report.ending === "stopped") {
    return { title: `Stopped ${whereItStopped(report)}. Nothing was changed`, text: THE_DRAFT_IS_AS_IT_WAS };
  }
  const why = whyItStopped(report);
  return {
    title: `The run stopped ${whereItStopped(report)}${why === "" ? "" : `: ${why}`}`,
    text: NOTHING_WAS_CHANGED_AFTER_A_FAILURE,
  };
}

export function explainThisResult(name: string): string {
  return `Explain this result of prompt-steering on ${name}.`;
}

export function chartInWords(report: Report): string {
  const parts = finishedRounds(report).map((round) => `round ${round.number}, ${round.passed} of ${report.challenges}`);
  if (report.baseline !== null) parts.unshift(`baseline, ${outOf(report.baseline)}`);
  return `${CHALLENGES_PASSED} by round: ${parts.join("; ")}.`;
}
