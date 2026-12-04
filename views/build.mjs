import { build } from "esbuild";
import { mkdir, readFile, writeFile } from "node:fs/promises";

const LOADERS = { ".svg": "dataurl", ".woff2": "dataurl", ".woff": "dataurl" };

async function bundle(entry, define = {}) {
  const result = await build({
    entryPoints: [entry],
    bundle: true,
    format: "esm",
    minify: true,
    target: "es2022",
    jsx: "automatic",
    jsxImportSource: "preact",
    loader: LOADERS,
    define,
    write: false,
    outdir: "dist",
  });
  const text = (ending) => result.outputFiles.find((file) => file.path.endsWith(ending))?.text ?? "";
  return { script: text(".js").replaceAll("</script", "<\\/script"), style: text(".css") };
}

async function page(template, parts) {
  let html = await readFile(template, "utf8");
  for (const [mark, text] of Object.entries(parts)) html = html.replace(mark, () => text);
  return html;
}

async function write(name, html) {
  await writeFile(`dist/${name}`, html);
  console.log(`dist/${name} ${Math.round(html.length / 1024)} kB`);
}

await mkdir("dist", { recursive: true });

const VIEWS = { "schema-ui": "Schema UI", "steering-progress": "Steering progress" };
const built = {};
for (const [name, title] of Object.entries(VIEWS)) {
  const view = await bundle(`src/${name}/main.tsx`);
  built[name] = await page("src/view.html", { "/*TITLE*/": title, "/*STYLE*/": view.style, "/*SCRIPT*/": view.script });
  await write(`${name}.html`, built[name]);
}

const fonts = await bundle("dev/fonts.css");
const host = await bundle("dev/host.ts", { VIEWS_HTML: JSON.stringify(built), FONT_CSS: JSON.stringify(fonts.style) });
await write("dev.html", await page("dev/host.html", { "/*STYLE*/": host.style, "/*SCRIPT*/": host.script }));
