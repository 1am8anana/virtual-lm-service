import { connectToClaude as connect } from "../shared/claude.ts";
import type { Host } from "./host.ts";
import type { Polled, Report } from "./report.ts";

export async function connectToClaude(): Promise<Host> {
  const claude = await connect<Report>("Steering progress");
  return {
    whenSteeringAnswers: claude.whenTheToolAnswers,
    pollSteering: (runId, name) => claude.call<Polled>("poll-steering", { run_id: runId, name }),
    tellClaude: claude.tellClaude,
    postIntoTheChat: claude.postIntoTheChat,
    whenTornDown: claude.whenTornDown,
  };
}
