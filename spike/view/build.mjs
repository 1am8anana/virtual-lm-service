import { build } from "esbuild";
import { mkdir, readFile, writeFile } from "node:fs/promises";

const result = await build({
  entryPoints: ["src/view.ts"],
  bundle: true,
  format: "esm",
  minify: true,
  target: "es2022",
  write: false,
});

const script = result.outputFiles[0].text.replaceAll("</script", "<\\/script");
const template = await readFile("src/view.html", "utf8");
const html = template.replace("/*SCRIPT*/", () => script);

await mkdir("dist", { recursive: true });
await writeFile("dist/view.html", html);
console.log(`dist/view.html ${html.length} characters`);
