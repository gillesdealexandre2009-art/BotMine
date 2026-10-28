// @ts-check
// Denúncias dentro do Minecraft: o jogador escolhe quem (entre os online), o motivo e conta o que aconteceu, sem sair do jogo.
// O servidor junta o que ele mesmo sabe (dimensão e local APROXIMADO), valida, aplica o limite de frequência e manda ao bot, que registra o
// incidente e avisa a equipe no Discord. Denúncia é informação para investigar: nunca pune, e vários reports não são prova por si só.
// Quem denuncia recebe um aviso de recebimento e, depois, um aviso de que a equipe analisou (sem dizer o resultado).
import { Player, system, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { config } from "../core/db.js";
import { confirmar, Lista, perguntar } from "../core/forms.js";
import { aproximar, CATEGORIAS_DENUNCIA, validarDenuncia } from "../core/incidentes_regras.js";
import { online, outros, TAG_SUMIDO } from "../core/jogadores.js";
import { ehStaff } from "../core/permissoes.js";
import { erro, msg, nomeDimensao, registrarErro } from "../core/util.js";
import * as textos from "../textos/denuncias.js";
import { avisosDoDenunciante, enviarIncidente, incidentesAbertos } from "./incidentes_cliente.js";

/** Última denúncia de cada jogador (ms): evita clique repetido; o limite de verdade (por hora, repetidas) é do bot. @type {Map<string, number>} */
const ultima = new Map();

/**
 * @param {Player} player
 * @returns {Record<string, any>} o que o servidor sabe (não o que o jogador disse): dimensão e local aproximado de quem denuncia
 */
function contextoDe(player) {
  const p = player.location;
  return { dim: player.dimension.id, x: aproximar(p.x), y: aproximar(p.y), z: aproximar(p.z) };
}

/**
 * @param {string} erroBot
 * @param {{ espera?: number, id?: number }} r
 */
function textoDoErro(erroBot, r) {
  switch (erroBot) {
    case "intervalo":
      return textos.ESPERA(r.espera ?? 60);
    case "limite_hora":
      return textos.LIMITE_HORA;
    case "repetida":
      return textos.REPETIDA(r.id ?? 0);
    case "desligado":
      return textos.DESLIGADO;
    case "descricao_curta":
      return textos.DESCRICAO_CURTA;
    case "sem_ponte":
    case "sem_resposta":
    case "falha":
      return textos.SEM_PONTE;
    default:
      return textos.INVALIDA;
  }
}

/**
 * Fluxo da denúncia: escolher quem, motivo e descrição, confirmar e enviar.
 * @param {Player} player
 * @param {() => any} [voltar]
 */
export async function menuDenunciar(player, voltar) {
  if (!config().denunciasLigadas) {
    erro(player, textos.DESLIGADO);
    return;
  }
  const alvos = outros(player)
    .filter((p) => !p.hasTag(TAG_SUMIDO))
    .sort((a, b) => a.name.localeCompare(b.name));
  if (!alvos.length) {
    msg(player, textos.NINGUEM);
    return;
  }
  const espera = (config().denunciaIntervaloSeg * 1000 - (Date.now() - (ultima.get(player.id) ?? 0))) / 1000;
  if (espera > 0) {
    erro(player, textos.ESPERA(Math.ceil(espera)));
    return;
  }
  const r = await perguntar(player, textos.TITULO, [
    { tipo: "lista", rotulo: textos.ROTULO_JOGADOR, opcoes: alvos.map((a) => a.name) },
    { tipo: "lista", rotulo: textos.ROTULO_CATEGORIA, opcoes: textos.CATEGORIAS_ROTULOS },
    { tipo: "texto", rotulo: textos.ROTULO_DESCRICAO, dica: textos.DICA_DESCRICAO },
  ]);
  if (!r) {
    if (voltar) await voltar();
    return;
  }
  const alvo = alvos[r[0]];
  const [categoria, categoriaRotulo] = CATEGORIAS_DENUNCIA[r[1]] ?? CATEGORIAS_DENUNCIA[CATEGORIAS_DENUNCIA.length - 1];
  const v = validarDenuncia({ categoria, descricao: String(r[2] ?? "") });
  if ("motivo" in v) {
    erro(player, v.motivo === "curta" ? textos.DESCRICAO_CURTA : textos.INVALIDA);
    return;
  }
  if (!alvo?.isValid) {
    erro(player, textos.INVALIDA);
    return;
  }
  if (!(await confirmar(player, { titulo: textos.TITULO_CONFIRMAR, texto: textos.CONFIRMAR(alvo.name, categoriaRotulo, v.descricao) }))) return;

  ultima.set(player.id, Date.now());
  const contexto = { ...contextoDe(player) };
  if (alvo.isValid) {
    const l = alvo.location;
    Object.assign(contexto, { alvo_dim: nomeDimensao(alvo.dimension.id), alvo_x: aproximar(l.x), alvo_y: aproximar(l.y), alvo_z: aproximar(l.z) });
  }
  const resposta = await enviarIncidente({
    origem: "denuncia",
    categoria,
    denunciante: { id: player.id, nome: player.name },
    alvo: { id: alvo.id, nome: alvo.name },
    descricao: v.descricao,
    contexto,
  });
  if (!player.isValid) return;
  if (!resposta.ok) {
    if (resposta.erro === "sem_resposta" || resposta.erro === "falha" || resposta.erro === "sem_ponte") ultima.delete(player.id);
    erro(player, textoDoErro(resposta.erro ?? "", resposta));
    return;
  }
  msg(player, textos.ENVIADA(resposta.id ?? 0));
  if (resposta.novo !== false) {
    const aviso = textos.AVISO_STAFF(resposta.id ?? 0, categoriaRotulo, alvo.name);
    for (const p of online()) if (ehStaff(p)) msg(p, aviso);
  }
}

/**
 * Incidentes abertos, para a equipe (somente leitura: quem decide e conclui é o Discord).
 * @param {Player} player
 * @param {() => any} [voltar]
 */
export async function menuIncidentesAbertos(player, voltar) {
  if (!ehStaff(player)) {
    erro(player, "Só a equipe vê os incidentes.");
    return;
  }
  const lista = await incidentesAbertos();
  const tela = new Lista(textos.TITULO_ABERTOS).texto(textos.CORPO_ABERTOS);
  if (!lista) tela.rotulo(textos.ABERTOS_INDISPONIVEL);
  else if (!lista.length) tela.rotulo(textos.ABERTOS_VAZIO);
  else for (const i of lista) tela.rotulo(textos.LINHA_ABERTO(i));
  await tela.voltar(voltar).abrir(player);
}

registrarComando({ nome: "denunciar", descricao: textos.DESC_COMANDO }, (p) => menuDenunciar(p));

// Ao entrar: avisa (sem resultado) as denúncias que a equipe já analisou.
world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (!initialSpawn) return;
  system.runTimeout(async () => {
    try {
      if (!player.isValid) return;
      for (const id of await avisosDoDenunciante(player.id)) if (player.isValid) msg(player, textos.AVISO_ANALISADA(id));
    } catch (e) {
      registrarErro("Denúncias: avisos", e);
    }
  }, 20 * 25);
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => ultima.delete(playerId));
