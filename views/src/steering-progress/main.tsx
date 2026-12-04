import { render } from "preact";

import { SteeringProgress } from "./SteeringProgress.tsx";
import { connectToClaude } from "./claude_host.ts";
import "./steering-progress.css";

const host = await connectToClaude();
render(<SteeringProgress host={host} />, document.getElementById("view")!);
