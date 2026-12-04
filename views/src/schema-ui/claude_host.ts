import {
  App,
  type McpUiHostContext,
  applyDocumentTheme,
  applyHostFonts,
  applyHostStyleVariables,
} from "@modelcontextprotocol/ext-apps";

import type { Host, Proposed, Refused, Save, Saved, Synced } from "./host.ts";

function dressLikeTheHost(context: Partial<McpUiHostContext> | undefined): void {
  if (context?.theme) applyDocumentTheme(context.theme);
  if (context?.styles?.variables) applyHostStyleVariables(context.styles.variables);
  if (context?.styles?.css?.fonts) applyHostFonts(context.styles.css.fonts);
}

export async function connectToClaude(): Promise<Host> {
  const app = new App({ name: "Schema UI", version: "1.0.0" }, { availableDisplayModes: ["inline"] });
  let handler: ((answer: Proposed | Refused) => void) | undefined;
  let waiting: Proposed | Refused | undefined;

  app.ontoolresult = (result) => {
    const answer = result.structuredContent as Proposed | Refused | undefined;
    if (answer === undefined) return;
    if (handler === undefined) waiting = answer;
    else handler(answer);
  };
  app.onhostcontextchanged = dressLikeTheHost;

  await app.connect();
  dressLikeTheHost(app.getHostContext());

  async function call<Answer>(name: string, carried: Record<string, unknown>): Promise<Answer | Refused> {
    const result = await app.callServerTool({ name, arguments: carried });
    if (result.structuredContent === undefined) throw new Error(`${name} gave no answer`);
    return result.structuredContent as Answer | Refused;
  }

  return {
    whenWriteSpecAnswers(newHandler) {
      handler = newHandler;
      if (waiting !== undefined) newHandler(waiting);
      waiting = undefined;
    },
    saveSchema(save: Save) {
      return call<Saved>("save-schema", save);
    },
    syncProposal(proposalId, unsavedEdits) {
      return call<Synced>("sync-proposal", { proposal_id: proposalId, unsaved_edits: unsavedEdits });
    },
    async tellClaude(note) {
      await app.updateModelContext({ content: [{ type: "text", text: note }] });
    },
    async postIntoTheChat(line) {
      await app.sendMessage({ role: "user", content: [{ type: "text", text: line }] });
    },
  };
}
