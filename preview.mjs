// Serve the native GBDK cartridge with the installed ModRetro player's bezel and controls.
import { createHash } from "node:crypto";
import { cp, mkdtemp, readFile, readdir, rm, writeFile } from "node:fs/promises";
import { homedir, tmpdir } from "node:os";
import path from "node:path";
import { createRequire, registerHooks } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";

const project = fileURLToPath(new URL("./", import.meta.url));
const templates = path.join(project, "web");
const romPath = JSON.parse(await readFile(path.join(templates, "gbstudio.json"), "utf8")).rom;
const cartridge = process.argv[2] || path.join(project, "build/Mad Max - Chapters 1 and 2.gbc");
const rom = await readFile(cartridge);
const battery = process.argv[3] ? await readFile(process.argv[3]) : null;
if (battery && battery.length !== 8192) throw new Error("Expected an 8 KiB Mad Max battery file");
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
// Give this play session its own snapshot. A later build cannot replace the
// ROM under a live tab or under a player who reloads the review link.
const web = await mkdtemp(path.join(tmpdir(), "mad-max-player-"));
try {
  await cp(templates, web, { recursive: true });
  await writeFile(path.join(web, romPath), rom);
  if (battery) {
    const configPath = path.join(web, "gbstudio.json");
    const config = JSON.parse(await readFile(configPath, "utf8"));
    config.previewBattery = "review.sav";
    await writeFile(path.join(web, config.previewBattery), battery);
    await writeFile(configPath, JSON.stringify(config));
  }
  const preview = await service.start(web, {
    assetsRoot: path.join(installed, "dist/web-annotations"),
    deviceAssetsRoot: path.join(installed, "assets/devices"),
    deviceAssetsFormat: readChromaticPackageFormat(installed),
    projectRoot: project, romPath, romSha256, romSizeBytes: rom.length,
    // A named review cartridge gets its own player snapshots, separate from development play.
    sourceRevision: (process.argv[2] ? path.basename(cartridge) + "@" : "release-") + romSha256
  });
  console.log(preview.url);
  console.log("ROM SHA-256", romSha256);
  await new Promise(resolve => {
    process.once("SIGINT", resolve);
    process.once("SIGTERM", resolve);
  });
} finally {
  await service.dispose();
  await rm(web, { recursive: true, force: true });
}
