// @ts-check
// /vulpus:resetjogador "nome" [confirmar]  (só o Dono): apaga TUDO o que o addon guarda de UMA pessoa (os dados dela, o estado dos primeiros passos, a biblioteca da
// jukebox, o progresso da masmorra e qualquer outra propriedade do mundo que traga o id dela), para ela voltar a ser "jogadora nova". Serve para testar a chegada de
// quem entra pela primeira vez (introdução, primeiros passos, cela) e para recomeçar alguém do zero. Funciona com a pessoa online ou offline (pelo nome salvo).
//  * Sem "confirmar" só MOSTRA o que seria apagado (nada muda). Com "confirmar" apaga, e antes grava um backup (vulpus:backup_reset) para dar para desfazer.
//  * NÃO mexe em inventário, mundo, construções, banimentos, moderação, clãs e listas compartilhadas, nem na conta do Discord (Caudas e XP de lá ficam).
//  * Se a pessoa for Dono ou da equipe, ganha a tag de teste (vulpus:teste_novato) para o jogo tratá-la como jogadora comum na introdução.
//    Para voltar ao normal: /tag "nome" remove vulpus:teste_novato
import { world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { apagarDadosDoJogador, lerMundo, salvarMundo, todosJogadores } from "../core/db.js";
import { ehDono } from "../core/dono.js";
import { ehStaff } from "../core/permissoes.js";
import { TAG_TESTE_NOVATO } from "../core/tutorial_gate.js";
import { erro, msg, ok, registrarErro } from "../core/util.js";
import { esquecerNovato } from "./novato.js";

/** @typedef {import("@minecraft/server").Player} Player */

const CHAVE_BACKUP = "vulpus:backup_reset";
const MAX_BACKUPS = 3;
/** Tags do fluxo de chegada que voltam ao começo (nunca as de cargo, dono ou equipe). */
const TAGS_DA_CHEGADA = ["vulpus:intro_feita", "vulpus:intro_aventura", "vulpus:chegada_pendente"];

/** @param {string} nome @returns {{ id: string, nome: string, online?: Player } | undefined} */
function acharPessoa(nome) {
  const alvo = nome.trim().toLowerCase();
  const online = world.getAllPlayers().find((p) => p.name.toLowerCase() === alvo);
  if (online) return { id: online.id, nome: online.name, online };
  const salvo = todosJogadores().find((j) => (j.dados.nome ?? "").toLowerCase() === alvo);
  return salvo ? { id: salvo.id, nome: salvo.dados.nome } : undefined;
}

/** Quais propriedades do mundo trazem o id da pessoa (o que seria apagado). @param {string} id */
export function propriedadesDe(id) {
  if (typeof id !== "string" || id.length < 8) return []; // id curto demais: não arrisca apagar o que não é dela
  return world.getDynamicPropertyIds().filter((chave) => chave !== CHAVE_BACKUP && chave.includes(id));
}

/** Guarda as propriedades que vão sumir (as 3 últimas resets ficam). @param {string} id @param {string} nome @param {[string, any][]} itens */
function guardarBackup(id, nome, itens) {
  const lista = /** @type {any[]} */ (lerMundo(CHAVE_BACKUP, []));
  const registro = { quando: Date.now(), nome, itens };
  const novo = [registro, ...(Array.isArray(lista) ? lista : [])].slice(0, MAX_BACKUPS);
  if (!salvarMundo(CHAVE_BACKUP, novo)) {
    // não coube (limite de uma propriedade): grava só os nomes das chaves e o resto vai para o log do servidor
    salvarMundo(CHAVE_BACKUP, [{ quando: registro.quando, nome, chaves: itens.map(([k]) => k) }, ...novo.slice(1)]);
    console.warn(`[Vulpus] Backup do reset de ${nome} grande demais: valores apenas no log.`);
    for (const [k, v] of itens) console.warn(`[Vulpus] reset ${nome}: ${k} = ${String(v).slice(0, 400)}`);
  }
}

registrarComando(
  {
    nome: "resetjogador",
    descricao: "(Dono) Apaga tudo o que o addon guarda de um jogador (online ou offline) para ele voltar a ser novo. Sem 'confirmar', só mostra o que seria apagado",
    parametros: [
      { nome: "nome", tipo: "texto" },
      { nome: "confirmar", tipo: "texto", opcional: true },
    ],
  },
  (p, args) => {
    try {
      if (!ehDono(p)) return erro(p, "§cSó o Dono pode usar isto.");
      const pessoa = acharPessoa(String(args[0] ?? ""));
      if (!pessoa) return erro(p, '§cNão achei esse jogador (online nem entre os que já entraram). Use o nome exato, por exemplo: /vulpus:resetjogador "nome"');
      const chaves = propriedadesDe(pessoa.id);
      const confirmou = String(args[1] ?? "").toLowerCase() === "confirmar";
      if (!confirmou) {
        msg(p, `§eIsto apagaria §f${chaves.length}§e propriedade(s) de §f${pessoa.nome}§e (dados do jogo, primeiros passos, jukebox, masmorra...). Inventário, mundo, banimentos e a conta do Discord NÃO são mexidos.`);
        msg(p, `§7Para apagar de verdade: §f/vulpus:resetjogador "${pessoa.nome}" confirmar §7(grava um backup antes).`);
        return;
      }
      const itens = /** @type {[string, any][]} */ (chaves.map((k) => [k, world.getDynamicProperty(k)]));
      guardarBackup(pessoa.id, pessoa.nome, itens);
      apagarDadosDoJogador(pessoa.id, chaves);
      esquecerNovato(pessoa.id);
      if (pessoa.online?.isValid) {
        for (const tag of TAGS_DA_CHEGADA) if (pessoa.online.hasTag(tag)) pessoa.online.removeTag(tag);
        if ((ehDono(pessoa.online) || ehStaff(pessoa.online)) && !pessoa.online.hasTag(TAG_TESTE_NOVATO)) pessoa.online.addTag(TAG_TESTE_NOVATO);
      }
      ok(p, `§aPronto: apaguei §f${chaves.length}§a propriedade(s) de §f${pessoa.nome}§a (backup guardado). ${pessoa.online ? "Ele precisa sair e entrar de novo para ser tratado como novato." : "Da próxima vez que entrar, ele será tratado como novato."}`);
      if (pessoa.online && (ehDono(pessoa.online) || ehStaff(pessoa.online))) {
        msg(p, `§7${pessoa.nome} é da equipe: ganhou a tag de teste e a introdução o trata como jogador comum. Para voltar ao normal: §f/tag "${pessoa.nome}" remove ${TAG_TESTE_NOVATO}`);
      }
    } catch (e) {
      registrarErro("Reset de jogador", e);
      erro(p, "§cDeu erro ao resetar (veja o log do servidor). Nada foi apagado pela metade: o backup vem antes.");
    }
  },
);
