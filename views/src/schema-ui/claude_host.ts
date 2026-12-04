import { connectToClaude as connect } from "../shared/claude.ts";
import type { Host, Proposed, Saved, Synced } from "./host.ts";

export async function connectToClaude(): Promise<Host> {
  const claude = await connect<Proposed>("Schema UI");
  return {
    whenWriteSpecAnswers: claude.whenTheToolAnswers,
    saveSchema: (save) => claude.call<Saved>("save-schema", save),
    syncProposal: (proposalId, unsavedEdits) =>
      claude.call<Synced>("sync-proposal", { proposal_id: proposalId, unsaved_edits: unsavedEdits }),
    tellClaude: claude.tellClaude,
    postIntoTheChat: claude.postIntoTheChat,
  };
}
