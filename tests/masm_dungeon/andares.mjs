import { melhorPlano, aplicarFormas } from "../../addon/vulpus_bp/scripts/sistemas/masm_plano.js";
import { construirAndar } from "../../addon/vulpus_bp/scripts/sistemas/masm_construir.js";
import { TEMAS } from "../../addon/vulpus_bp/scripts/sistemas/masm_temas.js";
const CONFIG_ANDARES = [{ N: 120, salas: 9 }, { N: 130, salas: 11 }, { N: 140, salas: 13 }, { N: 150, salas: 15 }, { N: 170, salas: 17 }, { N: 190, salas: 19 }];
let _x = 1000; const pos = CONFIG_ANDARES.map((c) => { const r = { x0: _x, z0: 1000 }; _x += c.N + 20; return r; });
let falhas = 0;
const ok = (c, m) => { if (!c) { falhas++; console.log("  FALHA:", m); } };
for (let i = 0; i < 6; i++) {
  const cfg = CONFIG_ANDARES[i], tema = TEMAS[i];
  const plano = melhorPlano({ N: cfg.N, salas: cfg.salas, semente: (12345 + (i + 1) * 7919) | 0 });
  aplicarFormas(plano, tema.forma);
  const blocos = new Map(); let sets = 0;
  const p = {
    set: (x, y, z, id) => { blocos.set(`${x},${y},${z}`, id); sets++; },
    fill: (x1, y1, z1, x2, y2, z2, id) => { for (let x = Math.min(x1, x2); x <= Math.max(x1, x2); x++) for (let y = Math.min(y1, y2); y <= Math.max(y1, y2); y++) for (let z = Math.min(z1, z2); z <= Math.max(z1, z2); z++) { blocos.set(`${x},${y},${z}`, id); sets++; } },
    id: (x, y, z) => blocos.get(`${x},${y},${z}`),
    existe: (x, y, z) => blocos.has(`${x},${y},${z}`),
  };
  const gen = construirAndar(p, { x0: pos[i].x0, z0: pos[i].z0, yPiso: -50, andar: i + 1, decoracao: true, semente: (12345 + (i + 1) * 31) | 0 }, tema, plano, () => {});
  let r; try { do { r = gen.next(); } while (!r.done); } catch (e) { console.log("ERRO andar", i + 1, e.stack.split("\n").slice(0, 4).join(" | ")); falhas++; continue; }
  const A = r.value;
  const volta = A.portais.find((q) => q.nome === "volta"), desce = A.portais.find((q) => q.nome === "desce");
  const dist = (pt, z) => { const cx = (z.x1 + z.x2 + 1) / 2, cz = (z.z1 + z.z2 + 1) / 2; return Math.hypot(pt.x - cx, pt.z - cz); };
  const bloco = (x, y, z) => blocos.get(`${Math.floor(x)},${Math.floor(y)},${Math.floor(z)}`);
  const livre = (pt) => { const b0 = bloco(pt.x, pt.y, pt.z), b1 = bloco(pt.x, pt.y + 1, pt.z); const v = (id) => !id || id === "minecraft:air" || /carpet|candle|lantern|grass|mushroom|roots|web/.test(id); return v(b0) && v(b1); };
  let linha = `andar ${i + 1} (${tema.id}) N=${cfg.N}: ${A.salas.length} salas, ${(sets / 1000).toFixed(0)}k blocos postos, salas: `;
  const ent = A.salas.find((s) => s.papel === "entrada"), boss = A.salas.find((s) => s.papel === "boss");
  linha += `entrada ${ent.w}x${ent.h}, boss ${boss.w}x${boss.h}`;
  if (volta) {
    const dv = dist(A.chegada, volta.zona);
    linha += ` | chegada→arco volta ${dv.toFixed(1)} blocos`;
    ok(dv >= 7, `chegada a só ${dv.toFixed(1)} blocos do arco de voltar`);
    ok(livre(A.chegada), "ponto de chegada bloqueado");
    const dvv = dist(volta.chegada, volta.zona); ok(dvv >= 2.5 && livre(volta.chegada), `chegada do arco 'volta' ruim (${dvv.toFixed(1)})`);
  } else ok(false, "sem arco volta");
  if (desce) {
    const dd = dist(desce.chegada, desce.zona);
    linha += ` | retorno→arco desce ${dd.toFixed(1)} blocos`;
    ok(dd >= 6, `retorno a só ${dd.toFixed(1)} blocos do arco de descer`);
    ok(livre(desce.chegada), "ponto de retorno bloqueado");
    ok(desce.chegada.z >= boss.z && desce.chegada.z <= boss.z + boss.h && desce.chegada.x >= boss.x && desce.chegada.x <= boss.x + boss.w, "retorno fora da sala do boss");
  } else if (i < 5) ok(false, "sem arco desce");
  if (tema.id === "fim") { const forja = [...blocos.values()].filter((v) => v === "vulpus:forja_dragao").length; ok(forja === 1, `a Forja do Dragão aparece 1 vez na entrada do Fim (achou ${forja})`); }
  console.log(linha);
}
console.log(falhas ? `FALHA ${falhas} problema(s)` : "construção dos 6 andares OK"); if (falhas) process.exitCode=1;
