import { execFileSync } from "node:child_process";
import { cpSync, mkdirSync, rmSync } from "node:fs";
import { fileURLToPath } from "node:url";

const here = fileURLToPath(new URL(".", import.meta.url));
const stage = `${here}build/stage`;
const installer = `${here}virtual-api-service.mcpb`;
const mcpb = `${here}node_modules/.bin/mcpb`;

function run(command, args, folder) {
  execFileSync(command, args, { cwd: folder, stdio: "inherit" });
}

rmSync(stage, { recursive: true, force: true });
rmSync(installer, { force: true });
mkdirSync(stage, { recursive: true });
for (const file of ["manifest.json", "package.json", "package-lock.json"]) {
  cpSync(`${here}${file}`, `${stage}/${file}`);
}
run("npm", ["ci", "--omit=dev", "--ignore-scripts", "--no-audit", "--no-fund"], stage);
rmSync(`${stage}/package.json`);
rmSync(`${stage}/package-lock.json`);
run(mcpb, ["validate", `${stage}/manifest.json`], here);
run(mcpb, ["pack", stage, installer], here);
