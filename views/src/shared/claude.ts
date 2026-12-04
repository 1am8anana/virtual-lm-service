import {
  App,
  type McpUiHostContext,
  applyDocumentTheme,
  applyHostFonts,
  applyHostStyleVariables,
} from "@modelcontextprotocol/ext-apps";

import type { Refused } from "./refusal.ts";

export type Claude<Opened> = {
  whenTheToolAnswers(handler: (answer: Opened | Refused) => void): void;
  call<Answer>(tool: string, carried: Record<string, unknown>): Promise<Answer | Refused>;
  tellClaude(note: string): Promise<void>;
  postIntoTheChat(line: string): Promise<void>;
  whenTornDown(handler: () => void): void;
};

function dressLikeTheHost(context: Partial<McpUiHostContext> | undefined): void {
  if (context?.theme) applyDocumentTheme(context.theme);
  if (context?.styles?.variables) applyHostStyleVariables(context.styles.variables);
  if (context?.styles?.css?.fonts) applyHostFonts(context.styles.css.fonts);
}

export async function connectToClaude<Opened>(viewName: string): Promise<Claude<Opened>> {
  const app = new App({ name: viewName, version: "1.0.0" }, { availableDisplayModes: ["inline"] });
  let handler: ((answer: Opened | Refused) => void) | undefined;
  let waiting: Opened | Refused | undefined;
  let tornDown: (() => void) | undefined;

  app.ontoolresult = (result) => {
    const answer = result.structuredContent as Opened | Refused | undefined;
    if (answer === undefined) return;
    if (handler === undefined) waiting = answer;
    else handler(answer);
  };
  app.onhostcontextchanged = dressLikeTheHost;
  app.onteardown = async () => {
    tornDown?.();
    return {};
  };

  await app.connect();
  dressLikeTheHost(app.getHostContext());

  return {
    whenTheToolAnswers(newHandler) {
      handler = newHandler;
      if (waiting !== undefined) newHandler(waiting);
      waiting = undefined;
    },
    async call<Answer>(tool: string, carried: Record<string, unknown>) {
      const result = await app.callServerTool({ name: tool, arguments: carried });
      if (result.structuredContent === undefined) throw new Error(`${tool} gave no answer`);
      return result.structuredContent as Answer | Refused;
    },
    async tellClaude(note) {
      await app.updateModelContext({ content: [{ type: "text", text: note }] });
    },
    async postIntoTheChat(line) {
      await app.sendMessage({ role: "user", content: [{ type: "text", text: line }] });
    },
    whenTornDown(newHandler) {
      tornDown = newHandler;
    },
  };
}
