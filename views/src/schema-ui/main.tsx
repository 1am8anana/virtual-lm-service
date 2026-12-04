import { render } from "preact";

import { SchemaUi } from "./SchemaUi.tsx";
import { connectToClaude } from "./claude_host.ts";
import "./schema-ui.css";

const host = await connectToClaude();
render(<SchemaUi host={host} />, document.getElementById("view")!);
