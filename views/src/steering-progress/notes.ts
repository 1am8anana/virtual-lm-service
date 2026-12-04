import type { Report } from "./report.ts";
import * as words from "./words.ts";

export function aboutTheEnding(report: Report): string {
  const ending = report.ending === null ? "" : words.ENDING_BADGE[report.ending];
  const outcome = words.outcome(report);
  return [
    `The prompt-steering run on ${report.name} has ended: ${ending}.`,
    `${outcome.title}. ${outcome.text}`,
    "The progress view shows this to the user. Read the report with read-steering-report before you explain it.",
    "This note takes the place of every earlier note from this view.",
  ].join(" ");
}
