// Serve the native GBDK cartridge with the installed ModRetro player's bezel and controls.
import { createHash } from "node:crypto";
import { readFile, readdir } from "node:fs/promises";
import { homedir } from "node:os";
import path from "node:path";
import { createRequire, registerHooks } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";

const project = fileURLToPath(new URL("./", import.meta.url));
const web = path.join(project, "build/web/mad-max");
const romPath = JSON.parse(await readFile(path.join(web, "gbstudio.json"), "utf8")).rom;
const rom = await readFile(path.join(web, romPath));
if (!rom.equals(await readFile(path.join(project, "build/Mad Max - Chapters 1 and 2.gbc")))) {
  throw new Error("Rebuild the web export to match the release cartridge.");
}
const cache = path.join(homedir(), ".codex/plugins/cache/openai-curated-remote/modretro-chromatic");
const installed = process.env.MODRETRO_PLUGIN_ROOT || path.join(cache,
  (await readdir(cache)).sort((a,b) => b.localeCompare(a, undefined, {numeric:true}))[0]);
const load = relative => import(pathToFileURL(path.join(installed, relative)).href);
// The compact plugin bundles its MCP server; its standalone capture module
// resolves PNG support from the installed GB Studio toolchain.
const studio = process.env.GB_STUDIO_ROOT || path.join(homedir(),
  "Library/Application Support/modretro-chromatic/toolchain/.local/vendor/gb-studio");
const studioRequire = createRequire(path.join(studio, "package.json"));
registerHooks({
  resolve(name, context, next) {
    if (name === "pngjs") return { url: pathToFileURL(studioRequire.resolve(name)).href, shortCircuit: true };
    return next(name, context);
  }
});
const { WebPreviewService } = await load("dist/web-preview.js");
const { readChromaticPackageFormat } = await load("scripts/chromatic-runtime.mjs");
const romSha256 = createHash("sha256").update(rom).digest("hex");
const service = new WebPreviewService();
const preview = await service.start(web, {
  assetsRoot: path.join(installed, "dist/web-annotations"),
  deviceAssetsRoot: path.join(installed, "assets/devices"),
  deviceAssetsFormat: readChromaticPackageFormat(installed),
  projectRoot: project, romPath, romSha256, romSizeBytes: rom.length,
  sourceRevision: "release-" + romSha256
});
console.log(preview.url);
// Keep the local preview available for the player's session.
const keepAlive = setInterval(() => {}, 60000);
await new Promise(resolve => {
  process.once("SIGINT", resolve);
  process.once("SIGTERM", resolve);
});
clearInterval(keepAlive);
await service.dispose();
