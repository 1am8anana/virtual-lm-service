export type Count = { passed: number; total: number };

export type RoundCount = { number: number; step: number; passed: number | null; total: number | null };

export type Ending = "nothing_to_do" | "all_passed" | "round_limit_reached" | "no_improvement" | "stopped" | "failed";

export type Phase =
  | "waiting"
  | "writing_the_review_standard"
  | "checking_the_current_instruction"
  | "in_a_round"
  | "ended";

export type Report = {
  name: string;
  run_id: number;
  state: "waiting" | "running" | "ended";
  ending: Ending | null;
  failed_because: string | null;
  pass_criteria: "exact_match" | "review";
  round_limit: number;
  challenges: number;
  starts_from_an_instruction: boolean;
  now: { phase: Phase; round: number | null; step: number | null; batches_done: number; batches_total: number };
  baseline: Count | null;
  rounds: RoundCount[];
  rounds_used: number;
  best_round: number | null;
  kept_round: number | null;
  challenges_the_standard_did_not_cover: number;
  ask_every_seconds?: number;
};

export type WhyReplaced = "a_newer_run" | "the_challenges_changed" | "the_service_was_deleted";

export type Replaced = { name: string; run_id: number; state: "replaced"; replaced_because: WhyReplaced };

export type Polled = Report | Replaced;

export type Finished = { number: number; passed: number };

export const MOST_LABELS = 12;
export const LABEL_STEPS = [2, 5, 10, 20, 50];
export const STEPS_IN_A_ROUND = 5;

export function isReplaced(polled: Polled): polled is Replaced {
  return polled.state === "replaced";
}

export function finishedRounds(report: Report): Finished[] {
  return report.rounds.flatMap((round) => (round.passed === null ? [] : [{ number: round.number, passed: round.passed }]));
}

export function hasAChart(report: Report): boolean {
  return finishedRounds(report).length > 0 && report.ending !== "failed" && report.ending !== "nothing_to_do";
}

export function roundsToLabel(roundLimit: number): number[] {
  const every = Array.from({ length: roundLimit }, (_, index) => index + 1);
  if (roundLimit <= MOST_LABELS) return every;
  for (const step of LABEL_STEPS) {
    const labels = every.filter((round) => round === 1 || round === roundLimit || round % step === 0);
    if (labels.length <= MOST_LABELS) return labels;
  }
  return [1, roundLimit];
}

export function roundToMark(report: Report): number | null {
  if (report.state !== "running" || report.now.round === null) return null;
  return report.round_limit <= MOST_LABELS ? report.now.round : null;
}

export function acrossThePlot(round: number, roundLimit: number): number {
  return roundLimit <= 1 ? 0 : (round - 1) / (roundLimit - 1);
}

export function downThePlot(passed: number, total: number): number {
  return total <= 0 ? 1 : 1 - passed / total;
}

export function marksOnTheSide(total: number): number[] {
  return total > 0 && total % 2 === 0 ? [total, total / 2, 0] : [total, 0];
}

export function roundToShow(report: Report): number | null {
  return report.state === "ended" ? report.kept_round : report.best_round;
}

export function theBaselineIsKept(report: Report): boolean {
  const noRoundWasKept = report.ending === "no_improvement" || (report.ending === "stopped" && report.kept_round === null);
  return noRoundWasKept && report.baseline !== null;
}

export function roundsThatTie(report: Report): number[] {
  const finished = finishedRounds(report);
  const theBestRoundWasKept = report.ending === "round_limit_reached" || report.ending === "stopped";
  if (theBestRoundWasKept && report.kept_round !== null) {
    const kept = finished.find((round) => round.number === report.kept_round);
    return finished.filter((round) => round.number !== report.kept_round && round.passed === kept?.passed).map((round) => round.number);
  }
  if (theBaselineIsKept(report)) {
    return finished.filter((round) => round.passed === report.baseline?.passed).map((round) => round.number);
  }
  return [];
}

export function whereItStopped(report: Report): string {
  return report.rounds_used === 0 ? "before round 1" : `in round ${report.rounds_used}`;
}

export function whyItStopped(report: Report): string {
  const first = (report.failed_because ?? "").split(/[.:](\s|$)/)[0].trim();
  return first === "" ? "" : first.charAt(0).toLowerCase() + first.slice(1);
}
