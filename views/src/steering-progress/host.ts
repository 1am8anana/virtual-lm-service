import type { Refused } from "../shared/refusal.ts";
import type { Polled, Report } from "./report.ts";

export type Host = {
  whenSteeringAnswers(handler: (answer: Report | Refused) => void): void;
  pollSteering(runId: number, name: string): Promise<Polled | Refused>;
  tellClaude(note: string): Promise<void>;
  postIntoTheChat(line: string): Promise<void>;
  whenTornDown(handler: () => void): void;
};
