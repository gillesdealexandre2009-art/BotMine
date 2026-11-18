// Gera os banners do Discord (assets/banners/*.webp) no estilo do site: quadro de madeira com a Kiza, cena de Minecraft ao fundo e
// título em Fredoka.   node tools/banners/gerar_banners.mjs [nome ...]
// Precisa de Chrome, Python (serve a pasta Projetos e converte para WebP) e dos arquivos do SiteMine ao lado deste repositório.
import { spawn, execFileSync } from "node:child_process";
import { existsSync, mkdtempSync, writeFileSync, mkdirSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const AQUI = dirname(fileURLToPath(import.meta.url));
const RAIZ = resolve(AQUI, "..", "..");
const PROJETOS = resolve(RAIZ, "..");
const SAIDA = join(RAIZ, "assets", "banners");
const CHROME = ["C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"].find(existsSync);
const BANNERS = JSON.parse(readFileSync(join(AQUI, "banners.json"), "utf8"));
const so = process.argv.slice(2);
const dorme = (ms) => new Promise((r) => setTimeout(r, ms));
const portaWeb = 8770 + Math.floor(Math.random() * 20);
const web = spawn("python", ["-m", "http.server", String(portaWeb), "--bind", "127.0.0.1"], { cwd: PROJETOS, stdio: "ignore" });
const porta = 9850 + Math.floor(Math.random() * 100);
const chrome = spawn(CHROME, ["--headless=new", `--remote-debugging-port=${porta}`, `--user-data-dir=${mkdtempSync(join(tmpdir(), "bn_"))}`, "--disable-gpu", "--no-first-run", "about:blank"], { stdio: "ignore" });
try {
  for (let i = 0; i < 60; i++) {
    try {
      if ((await fetch(`http://127.0.0.1:${porta}/json/version`)).ok) break;
    } catch {
      /* abrindo */
    }
    await dorme(250);
  }
  const alvo = await (await fetch(`http://127.0.0.1:${porta}/json/new?about:blank`, { method: "PUT" })).json();
  const ws = new WebSocket(alvo.webSocketDebuggerUrl);
  await new Promise((ok) => ws.addEventListener("open", ok));
  let n = 0;
  const pend = new Map();
  ws.addEventListener("message", (e) => {
    const m = JSON.parse(e.data);
    if (m.id && pend.has(m.id)) pend.get(m.id)(m.result);
  });
  const envia = (method, params = {}) => new Promise((ok) => {
    pend.set(++n, ok);
    ws.send(JSON.stringify({ id: n, method, params }));
  });
  mkdirSync(join(AQUI, "saida"), { recursive: true });
  for (const [nome, cfg] of Object.entries(BANNERS)) {
    if (so.length && !so.includes(nome)) continue;
    const alt = cfg.alto ? 600 : 500;
    await envia("Emulation.setDeviceMetricsOverride", { width: 1500, height: alt, deviceScaleFactor: 1, mobile: false });
    await envia("Page.navigate", { url: `http://127.0.0.1:${portaWeb}/BotVulpus/tools/banners/banner.html?cfg=${encodeURIComponent(JSON.stringify(cfg))}` });
    await dorme(2000);
    const foto = await envia("Page.captureScreenshot", { format: "png", clip: { x: 0, y: 0, width: 1500, height: alt, scale: 1 } });
    const png = join(AQUI, "saida", `${nome}.png`);
    writeFileSync(png, Buffer.from(foto.data, "base64"));
    execFileSync("python", ["-c", `from PIL import Image; Image.open(r"${png}").convert("RGB").save(r"${join(SAIDA, nome + ".webp")}", quality=90, method=6)`]);
    console.log("ok", nome);
  }
} finally {
  chrome.kill();
  web.kill();
}
process.exit(0);
