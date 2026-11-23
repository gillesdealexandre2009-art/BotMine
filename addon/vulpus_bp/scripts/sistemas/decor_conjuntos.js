// @ts-check
// Conjuntos de mobília em escala real (ferramenta da EQUIPE nesta versão): /vulpus:conjunto <nome> coloca todas as peças de uma vez, se houver espaço, e quebrar uma peça
// desfaz o conjunto inteiro (as peças viram item, nada some). A venda para jogadores só entra depois que a equipe aprovar as prévias e o preço (diagnóstico, seção 19).
import { system, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { erro, msg, ok, registrarErro } from "../core/util.js";
import { CONJUNTOS, conferirEspaco, passosDoYaw, planejar } from "./decor_conjuntos_regras.js";

const CHAVE = "vulpus:decor_conjuntos";
const MAX_REGISTROS = 400;

/** @returns {{ dim: string, pecas: { x: number, y: number, z: number }[] }[]} */
const registros = () => {
  const v = lerMundo(CHAVE, []);
  return Array.isArray(v) ? v : [];
};

registrarComando(
  {
    nome: "conjunto",
    descricao: "Equipe: coloca um conjunto de mobília em escala real onde você olha (lista: /vulpus:conjunto)",
    staff: true,
    parametros: [{ nome: "nome", tipo: "texto", opcional: true }],
  },
  (p, [nome]) => {
    const id = String(nome ?? "").trim().toLowerCase();
    if (!id || !CONJUNTOS[id]) {
      return msg(p, `§7Conjuntos: ${Object.entries(CONJUNTOS).map(([k, c]) => `§f${k}§7 (${c.nome}, ${c.lugares} lugares)`).join(", ")}`);
    }
    const alvo = p.getBlockFromViewDirection({ maxDistance: 8 });
    if (!alvo) return erro(p, "§cOlhe para um bloco do chão (até 8 blocos de distância).");
    const topo = alvo.block.above();
    const origem = { x: topo.x, y: topo.y, z: topo.z };
    const pecas = planejar(id, origem, passosDoYaw(p.getRotation().y));
    const dim = p.dimension;
    const espaco = conferirEspaco(
      pecas,
      (x, y, z) => !!dim.getBlock({ x, y, z })?.isAir,
      (x, y, z) => {
        const b = dim.getBlock({ x, y, z });
        return !!b && !b.isAir && !b.isLiquid;
      },
    );
    if (!espaco.ok) return erro(p, `§cNão cabe aí: ${espaco.motivos.slice(0, 3).join("; ")}.`);
    try {
      for (const peca of pecas) {
        const bloco = dim.getBlock({ x: peca.x, y: peca.y, z: peca.z });
        if (!bloco) throw new Error("trecho descarregado");
        bloco.setType(peca.bloco);
        if (peca.olha) {
          try {
            bloco.setPermutation(bloco.permutation.withState("minecraft:cardinal_direction", peca.olha));
          } catch {
            /* bloco sem frente: segue */
          }
        }
      }
      const lista = registros();
      lista.push({ dim: dim.id, pecas: pecas.map((x) => ({ x: x.x, y: x.y, z: x.z })) });
      salvarMundo(CHAVE, lista.slice(-MAX_REGISTROS));
      ok(p, `§a${CONJUNTOS[id].nome} colocado (${pecas.length} peças). Quebrar uma peça desfaz o conjunto e devolve tudo como item.`);
    } catch (e) {
      registrarErro("Conjunto de mobília: colocar", e);
      erro(p, "§cNão consegui colocar tudo (trecho descarregado?).");
    }
  },
);

// quebrou uma peça de um conjunto: o resto também sai, como item (nada some)
world.afterEvents.playerBreakBlock.subscribe(({ block, dimension }) => {
  try {
    const lista = registros();
    const i = lista.findIndex((r) => r.dim === dimension.id && r.pecas.some((q) => q.x === block.x && q.y === block.y && q.z === block.z));
    if (i < 0) return;
    const [reg] = lista.splice(i, 1);
    salvarMundo(CHAVE, lista);
    system.run(() => {
      for (const q of reg.pecas) {
        if (q.x === block.x && q.y === block.y && q.z === block.z) continue;
        const b = dimension.getBlock(q);
        if (b && b.typeId.startsWith("vulpus:decor_")) dimension.runCommand(`setblock ${q.x} ${q.y} ${q.z} air destroy`); // "destroy" solta o item
      }
    });
  } catch (e) {
    registrarErro("Conjunto de mobília: quebrar", e);
  }
});
