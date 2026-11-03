// @ts-check
// Textos dos duelos (v2).

export const TITULO = "Duelos";
export const CMD_DUELOS = "Duelos 1x1: rankeado, casual, desafio, assistir, kits e arenas";
export const CMD_SAIR = "Sai da fila, desiste do duelo atual ou para de assistir";
export const CMD_DESAFIAR = "Desafia um jogador para um duelo (kit Clássico; pelo menu dá para escolher kit e mapa)";
export const CMD_ACEITAR = "Aceita o desafio de duelo que você recebeu";
export const CMD_CONSTRUIR = "(Dono) Constrói as arenas de duelo que faltam (o progresso aparece na tela)";

export const MODOS = Object.freeze({ rankeado: "Rankeado", casual: "Casual", desafio: "Desafio" });
export const QUALQUER = "Qualquer kit";
export const ALEATORIO = "Aleatório";

/** Nomes dos itens nos kits (prévia). */
export const NOME_ITEM = /** @type {Record<string, string>} */ ({
  iron_helmet: "Capacete de ferro", iron_chestplate: "Peitoral de ferro", iron_leggings: "Calças de ferro", iron_boots: "Botas de ferro",
  diamond_helmet: "Capacete de diamante", diamond_chestplate: "Peitoral de diamante", diamond_leggings: "Calças de diamante", diamond_boots: "Botas de diamante",
  chainmail_helmet: "Capacete de malha", chainmail_chestplate: "Peitoral de malha", chainmail_leggings: "Calças de malha", chainmail_boots: "Botas de malha",
  iron_sword: "Espada de ferro", diamond_sword: "Espada de diamante", stone_sword: "Espada de pedra", diamond_axe: "Machado de diamante",
  bow: "Arco", arrow: "Flechas", golden_apple: "Maçãs douradas", cooked_beef: "Bifes", shield: "Escudo", mace: "Maça", wind_charge: "Cargas de vento",
  iron_spear: "Lança de ferro",
});
export const NOME_ENCANTO = /** @type {Record<string, string>} */ ({ power: "Força", sharpness: "Afiação", protection: "Proteção" });

// ---------------------------------------------------------------- menu principal
/** @param {{ divisao: string, elo: number, v: number, d: number, x: number, seq: number, temporada: number, pos: number, fila: string, ativos: number }} a */
export const CORPO_MENU = (a) =>
  [
    `${a.divisao} §7· §f${a.elo} ELO §7· temporada §f${a.temporada}${a.pos ? ` §7· §e#${a.pos} no ranking` : ""}`,
    `§aVitórias: §f${a.v}  §cDerrotas: §f${a.d}  §eEmpates: §f${a.x}${a.seq > 1 ? `  §6Sequência: §f${a.seq}` : ""}`,
    a.fila ? `\n${a.fila}` : "",
    `\n§7Duelos 1x1 numa dimensão separada, ${a.ativos ? `§f${a.ativos} acontecendo agora§7` : "com várias arenas ao mesmo tempo"}. O que você carrega fica guardado e volta inteiro no fim.`,
    "§7No §frankeado§7 todo mundo cai na mesma fila e o kit é sorteado entre os que nenhum dos dois vetou.",
  ].join("\n");
export const BOTAO_RANKEADO = "Jogar rankeado";
export const BOTAO_CASUAL = "Jogar casual (escolha o kit)";
export const BOTAO_DESAFIAR = "Desafiar um jogador";
/** @param {number} n */
export const BOTAO_ASSISTIR = (n) => (n ? `Assistir duelos (${n})` : "Assistir duelos");
export const BOTAO_KITS = "Kits: ver e vetar";
export const BOTAO_ARENAS = "Arenas: ver e visitar";
export const BOTAO_RANKING = "Ranking da temporada";
export const BOTAO_STATS = "Minhas estatísticas";
export const BOTAO_COMO = "Como funciona";
export const BOTAO_SAIR_FILA = "Sair da fila / parar";
/** @param {string} nome */
export const BOTAO_ACEITAR = (nome) => `§aAceitar o desafio de ${nome}`;
export const BOTAO_RECUSAR = "§cRecusar o desafio";
export const COMO = [
  "§e1. Rankeado:§f uma fila só para todos. Quando aparece alguém de ELO parecido, o kit é sorteado entre os que nenhum dos dois vetou (cada um pode vetar 1 kit em Kits).",
  "§e2. Casual:§f escolha o kit (ou qualquer um). Não mexe no ELO.",
  "§e3. Desafio:§f chame alguém pelo nome, escolha kit e mapa. Ao fim, dá para pedir revanche.",
  "§e4. Na luta:§f 5 s de preparo parados, depois vale tudo até um cair. 5 minutos sem vencedor = empate.",
  "§e5. Derrota:§f cair, sair da arena, sair do jogo ou desistir. Sair ou desistir no rankeado tira ELO extra e dá 2 min de espera.",
  "§e6. Colocação:§f as 5 primeiras partidas de cada temporada valem mais. Depois aparecem as divisões: Bronze, Prata, Ouro, Platina, Diamante (III, II, I) e Nove Caudas.",
  "§e7. Justiça:§f várias partidas seguidas contra a mesma pessoa deixam de valer ELO (treino). Combinar resultado é infração (Art. 1 das regras).",
  "§e8. Itens:§f tudo que você carrega fica guardado e volta no fim. Ninguém perde nada.",
].join("\n");

// ---------------------------------------------------------------- fila e desafio
/** @param {string} veto */
export const ENTROU_RANK = (veto) => `§aVocê está na fila rankeada${veto ? ` §7(kit vetado: §f${veto}§7)` : ""}§a. Continue jogando: avisamos quando achar alguém.`;
/** @param {string} kit */
export const ENTROU_CASUAL = (kit) => `§aVocê está na fila casual (§f${kit}§a). Continue jogando: avisamos quando achar alguém.`;
export const SAIU_FILA = "§7Você saiu da fila de duelos.";
export const SAIU_FILA_MOTIVO = "§7Saiu da fila de duelos:";
export const JA_NA_FILA = "§eVocê já está na fila. Use /vulpus:sairduelo para sair.";
export const JA_EM_DUELO = "§cVocê já está em um duelo.";
export const NADA_PARA_SAIR = "Você não está na fila, em duelo nem assistindo.";
export const AGUARDE_PREPARO = "Aguarde: o duelo está sendo preparado.";
export const SAIA_DA_FILA = "Saia da fila antes (/vulpus:sairduelo).";
/** @param {number} s */
export const CASTIGO = (s) => `Você abandonou um duelo rankeado há pouco. Pode voltar à fila rankeada em ${s} s (o casual está liberado).`;
/** @param {string} modo @param {string} tempo */
export const NA_FILA = (modo, tempo) => `§b⚔ Procurando duelo §f${modo} §7· ${tempo} §8(/vulpus:sairduelo para sair)`;
export const NAO_PODE = {
  desligado: "Os duelos ainda não estão montados. Avise a equipe (Staff › Duelos).",
  assistindo: "Você está assistindo um duelo. Saia antes (/vulpus:sairduelo).",
  minigame: "Você está em um minigame ou evento. Saia dele antes.",
  combate: "Você está em combate. Espere alguns segundos.",
  dimensao: "Só dá estando no mundo normal (Overworld, Nether ou End).",
  espectador: "No modo espectador não dá.",
  guarda: "Você tem itens guardados de outro modo. Use /vulpus:sairminigame primeiro.",
};
export const DESAFIO_SI = "Você não pode desafiar você mesmo.";
/** @param {string} nome */
export const ALVO_OCUPADO = (nome) => `§f${nome}§c não pode duelar agora (em minigame, duelo, fila ou combate).`;
/** @param {string} nome */
export const DESAFIO_ENVIADO = (nome) => `§aDesafio enviado para §f${nome}§a. Ele(a) tem 45 s para aceitar.`;
/** @param {string} de @param {string} kit @param {string} mapa */
export const DESAFIO_RECEBIDO = (de, kit, mapa) => `§6⚔ §f${de}§6 desafiou você para um duelo §7(kit §f${kit}§7, mapa §f${mapa}§7). Abra Atividades › Duelos ou use §f/vulpus:aceitarduelo§7.`;
export const TITULO_DESAFIO = "§6⚔ Desafio!";
/** @param {string} de */
export const SUB_DESAFIO = (de) => `§f${de} §7quer duelar · /vulpus:aceitarduelo`;
export const DESAFIO_EXPIROU = "Esse desafio expirou.";
export const DESAFIANTE_SAIU = "Quem desafiou já saiu do jogo.";
export const DESAFIO_RECUSOU_VOCE = "§7Desafio recusado.";
/** @param {string} nome */
export const DESAFIO_RECUSADO = (nome) => `§7${nome} recusou o desafio.`;
export const SEM_ARENA = "Todas as arenas estão ocupadas agora. Tente de novo em instantes.";
export const NINGUEM_PARA_DESAFIAR = "Não há ninguém online livre para desafiar.";
export const ROTULO_JOGADOR = "Jogador";
export const ROTULO_KIT = "Kit";
export const ROTULO_MAPA = "Mapa";
export const ESCOLHA_KIT = "Duelo casual: kit";

// ---------------------------------------------------------------- partida
export const ENCONTRADO = "§a⚔ Duelo encontrado!";
/** @param {string} nome @param {string} rot */
export const ENCONTRADO_SUB = (nome, rot) => `§fcontra ${nome}${rot ? ` §7· ${rot}` : ""}`;
/** @param {string} nome @param {string} extra @param {string} kit @param {string} mapa */
export const ACHOU = (nome, extra, kit, mapa) => `§aOponente: §f${nome}${extra ? ` §7(${extra}§7)` : ""} §7· kit §f${kit} §7· §f${mapa}§a. Levando vocês em 3 s...`;
export const FALHA_ENTRADA = "§cNão consegui preparar o duelo. Você voltou para onde estava e nada foi perdido.";
export const REENTRA = "§7O duelo não pôde começar. Você voltou para a fila (na frente).";
/** @param {string} eu @param {string} outro */
export const VS = (eu, outro) => `§f${eu} §cVS §f${outro}`;
/** @param {string} info @param {string} kit @param {string} mapa */
export const VS_SUB = (info, kit, mapa) => `${info} §8· §7${kit} §8· §7${mapa}`;
/** @param {string} outro @param {string} kit @param {string} mapa @param {string} modo */
export const ABERTURA = (outro, kit, mapa, modo) => `§6[Duelo ${modo}] §fContra §e${outro} §7· kit §f${kit} §7· §f${mapa}§7. Começa em 5 s.`;
export const VALENDO = "§c§lLUTEM!";
/** @param {string} nome @param {number} vida @param {string} tempo */
export const HUD = (nome, vida, tempo) => `§cVS §f${nome} §c❤ ${vida} §7| §e${tempo}`;
/** @param {string} a @param {number} va @param {string} b @param {number} vb @param {string} tempo */
export const HUD_ESPECTADOR = (a, va, b, vb, tempo) => `§f${a} §c❤${va} §7x §f${b} §c❤${vb} §7| §e${tempo} §8(/vulpus:sairduelo)`;
export const DESISTIU = "§7Você desistiu do duelo.";
export const MOTIVOS = Object.freeze({ morte: "nocaute", queda: "queda da arena", fora: "saiu da arena", saiu: "saiu do jogo", desistiu: "desistência", tempo: "fim do tempo", erro: "erro no duelo" });
export const VITORIA = "§a§lVITÓRIA";
export const DERROTA = "§c§lDERROTA";
export const EMPATE = "§e§lEMPATE";
export const SUB_TREINO = "§7Treino: não valeu ELO";
/** @param {number} delta @param {number} elo @param {string} divisao */
export const VAR_ELO = (delta, elo, divisao) => `§${delta >= 0 ? "a" : "c"}${delta >= 0 ? "+" : ""}${delta} ELO §7→ §f${elo} §7(${divisao}§7)`;
export const TREINO = "§7Treino: vocês já se enfrentaram vezes demais na última hora; este duelo não alterou o ELO.";
export const CASUAL_FIM = "§7Fora do rankeado: o ELO não muda.";
/**
 * Resumo da luta (chat).
 * @param {{ empate: boolean, venceu: boolean, motivo: string, oponente: string, kit: string, mapa: string, duracao: string, dano: number, danoOutro: number, golpes: number, flechas: number, macas: number, elo: string }} r
 */
export const RESUMO = (r) =>
  [
    "§8§m                              ",
    `${r.empate ? "§e§lEMPATE" : r.venceu ? "§a§lVITÓRIA" : "§c§lDERROTA"} §r§7contra §f${r.oponente} §7(${r.motivo})`,
    `§7Kit §f${r.kit} §7· §f${r.mapa} §7· duração §f${r.duracao}`,
    `§7Dano causado §f${r.dano} §7· recebido §f${r.danoOutro} §7· golpes §f${r.golpes} §7· flechas §f${r.flechas} §7· maçãs §f${r.macas}`,
    r.elo,
    "§8§m                              ",
  ].join("\n");
/** @param {string} divisao */
export const NOVA_DIVISAO = (divisao) => `§6✦ Nova divisão: ${divisao}§6!`;
export const ESP_EMPATE = "§6[Duelo] §fTerminou empatado.";
/** @param {string} vencedor @param {string} perdedor @param {string} motivo */
export const FIM_LINHA = (vencedor, perdedor, motivo) => `§6[Duelo] §f${vencedor} §7venceu §f${perdedor} §7(${motivo}).`;
/** @param {string} nome @param {string} divisao */
export const SUBIU_DIVISAO = (nome, divisao) => `§6[Duelos] §f${nome} §7chegou à divisão ${divisao}§7!`;
export const REVANCHE_TITULO = "Revanche?";
/** @param {string} outro @param {string} kit */
export const REVANCHE_TEXTO = (outro, kit) => `Duelar de novo contra §e${outro}§r, com o kit §f${kit}§r? Só vale se os dois aceitarem em 20 segundos.`;
export const REVANCHE_SIM = "Revanche!";
export const REVANCHE_NAO = "Agora não";
export const REVANCHE_NAO_ROLOU = "§7Sem revanche desta vez.";

// ---------------------------------------------------------------- espectadores e arenas
export const TITULO_ASSISTIR = "Assistir duelos";
export const ASSISTIR_CORPO = "§7Você entra como espectador (suas coisas ficam guardadas) e volta quando o duelo acabar ou com §f/vulpus:sairduelo§7.";
export const NENHUM_DUELO = "§7Nenhum duelo acontecendo agora.";
/** @param {string} a @param {string} b @param {string} kit @param {string} mapa @param {string} modo */
export const LINHA_DUELO = (a, b, kit, mapa, modo) => `${a} x ${b}\n§7${modo} · ${kit} · ${mapa}`;
export const DUELO_ACABOU = "Esse duelo já acabou.";
export const ASSISTINDO = "§7Assistindo. Use §f/vulpus:sairduelo§7 para voltar.";
/** @param {string} mapa */
export const VISITANDO = (mapa) => `§7Visitando §f${mapa}§7 por até 2 minutos. Use §f/vulpus:sairduelo§7 para voltar antes.`;
export const PAROU_DE_ASSISTIR = "§7Você voltou.";
export const TITULO_ARENAS = "Arenas";
export const ARENAS_CORPO = "§7Cinco mapas, cada um com duas arenas. Toque em um para ver a descrição e visitar.";
export const ARENA_VISITA = "§7Você pode visitar como espectador por 2 minutos (suas coisas ficam guardadas).";
export const BOTAO_VISITAR = "Visitar agora (espectador)";
export const ARENA_OCUPADA = "As arenas desse mapa estão ocupadas agora. Assista um duelo ou tente depois.";

// ---------------------------------------------------------------- kits
export const TITULO_KITS = "Kits de duelo";
/** @param {string} veto */
export const KITS_CORPO = (veto) => `§7Toque em um kit para ver o que vem nele.\n§7No rankeado você pode vetar 1 kit: ele nunca será sorteado nas suas partidas.\n§fVetado: ${veto ? `§c${veto}` : "§7nenhum"}`;
/** @param {string} nome @param {boolean} vetado @param {number} v @param {number} d */
export const BOTAO_KIT = (nome, vetado, v, d) => `${vetado ? "§c✖ " : ""}${nome}${v + d ? `\n§7${v}V ${d}D` : ""}`;
/** @param {string} desc @param {string[]} itens */
export const KIT_DETALHE = (desc, itens) => `§f${desc}\n\n§7Vem com:\n${itens.map((i) => `§8- §f${i}`).join("\n")}`;
export const BOTAO_VETAR = "Vetar no rankeado";
export const BOTAO_TIRAR_VETO = "Tirar o veto";
export const VETO_TIRADO = "§7Veto retirado: todos os kits podem ser sorteados.";
/** @param {string} nome */
export const VETO_POSTO = (nome) => `§aKit §f${nome}§a vetado: ele não cai nas suas partidas rankeadas.`;

// ---------------------------------------------------------------- ranking e estatísticas
/** @param {number} t */
export const RANKING_TITULO = (t) => `Ranking · temporada ${t}`;
export const RANKING_VAZIO = "§7Ninguém no ranking ainda: o ranking mostra quem terminou as 5 partidas de colocação.";
/** @param {number} pos @param {string} nome @param {string} divisao @param {number} elo @param {boolean} eu */
export const RANKING_LINHA = (pos, nome, divisao, elo, eu) => `${pos <= 3 ? ["§6", "§f", "§c"][pos - 1] : "§e"}${pos}. ${eu ? "§a" : "§f"}${nome} §7· ${divisao} §7· §f${elo}`;
/** @param {number} t @param {{ n: string, e: number }[]} top */
export const TEMPORADA_ANTERIOR = (t, top) => (top.length ? `\n\n§7Campeões da temporada ${t}: ${top.map((x, i) => `§f${i + 1}. ${x.n} §8(${x.e})`).join(" §7· ")}` : "");
/** @param {string} nome @param {number} v @param {number} d */
export const STATS_KIT = (nome, v, d) => `§8- §f${nome}: §a${v}V §c${d}D §7(${Math.round((v / Math.max(1, v + d)) * 100)}%)`;
/** @param {{ divisao: string, elo: number, m: number, v: number, d: number, x: number, s: number, ms: number, cv: number, cd: number, jt: number, j: number, porKit: string[] }} a */
export const STATS = (a) =>
  [
    `${a.divisao} §7· §f${a.elo} ELO §7(maior: §f${a.m}§7)`,
    `§7Rankeado: §a${a.v}V §c${a.d}D §e${a.x}E §7· ${Math.round((a.v / Math.max(1, a.v + a.d)) * 100)}% de vitórias`,
    `§7Sequência atual §f${a.s} §7· maior §f${a.ms}`,
    `§7Partidas rankeadas: §f${a.jt} §7nesta temporada, §f${a.j} §7no total`,
    `§7Casual e desafios: §a${a.cv}V §c${a.cd}D`,
    a.porKit.length ? `\n§fPor kit:\n${a.porKit.join("\n")}` : "",
  ].join("\n");
/** @param {string} divisao @param {number} elo @param {number} v @param {number} d @param {number} m */
export const LINHA_PERFIL = (divisao, elo, v, d, m) => `\n§fDuelos: ${divisao} §7· §f${elo} ELO §7(${v}V ${d}D · maior ${m})`;
/** @param {number} t @param {string[]} linhas */
export const PLACAR = (t, linhas) => [`§6§l⚔ RANKING DE DUELOS`, `§7Temporada ${t}`, ...(linhas.length ? linhas : ["§7Ninguém ainda: jogue o rankeado!"])].join("\n");
/** @param {number} pos @param {string} nome @param {string} divisao @param {number} elo */
export const PLACAR_LINHA = (pos, nome, divisao, elo) => `${pos <= 3 ? ["§6", "§f", "§c"][pos - 1] : "§e"}${pos}. §f${nome} §7${divisao} §f${elo}`;
/** @param {number} t @param {{ n: string, e: number }[]} top */
export const TEMPORADA_NOVA = (t, top) => `§6[Duelos] §fComeçou a temporada §e${t}§f!${top.length ? ` Campeão(ã) da anterior: §e${top[0].n}§f.` : ""} §7Todo mundo refaz as 5 partidas de colocação.`;

// ---------------------------------------------------------------- staff
export const SO_EQUIPE = "Só a equipe usa este painel.";
export const SO_DONO = "Só o Dono pode fazer isso.";
export const TITULO_STAFF = "Duelos (staff)";
export const BOTAO_CONSTRUIR = "Construir ou reconstruir as arenas";
/** @param {number} n */
export const CONFIRMA_CONSTRUIR = (n) => `Isto reescreve as ${n} arenas de duelo (leva alguns minutos). Só funciona sem duelos em andamento. Continuar?`;
export const BOTAO_TEMPORADA = "Começar nova temporada";
/** @param {number} t */
export const CONFIRMA_TEMPORADA = (t) => `Fechar a temporada ${t}? O top 3 fica no histórico, o ranking zera e o ELO de cada um volta metade do caminho até 1000 (todo mundo refaz a colocação).`;
export const BOTAO_PLACAR_AQUI = "Pôr o placar de duelos aqui";
export const PLACAR_POSTO = "Placar de duelos posto aqui (atualiza sozinho).";
export const BOTAO_PLACAR_TIRAR = "Tirar o placar de duelos";
export const PLACAR_TIRADO = "Placar de duelos retirado.";
export const BOTAO_ENCERRAR = "Encerrar duelos em andamento";
/** @param {number} n */
export const ENCERRADOS = (n) => `§7${n} duelo(s) encerrado(s) sem valer ELO; os jogadores estão voltando.`;
export const BOTAO_LIMPAR_FILA = "Limpar a fila";
/** @param {number} n */
export const FILA_LIMPA = (n) => `§7Fila limpa (${n}).`;
export const BOTAO_VISITAR_STAFF = "Ir a uma arena (staff, sem guarda-volumes)";
/** @param {number} n */
export const CONSTRUINDO = (n) => `§7Construindo ${n} arena(s) de duelo, uma de cada vez. O progresso aparece na tela; cada arena já vale assim que fica pronta.`;
/** @param {number} n */
export const CONSTRUIDO = (n) => `§a✔ ${n} arena(s) de duelo prontas. Já dá para duelar!`;
/** @param {number} feitas @param {number} total */
export const CONSTRUCAO_PARCIAL = (feitas, total) => `§e${feitas} de ${total} arena(s) ficaram prontas. As prontas já valem para duelar; use "Construir as que faltam" para tentar as outras.`;
/** @param {number} total */
export const TODAS_PRONTAS = (total) => `Todas as ${total} arenas já estão prontas.`;
/** @param {number} n @param {string} mapa @param {number} feitas @param {number} total */
export const ARENA_PRONTA = (n, mapa, feitas, total) => `§a✔ Arena ${n} (${mapa}) pronta §7(${feitas}/${total}). Já dá para duelar nela.`;
/** @param {number} n @param {string} mapa @param {string} motivo */
export const ARENA_FALHOU = (n, mapa, motivo) => `Arena ${n} (${mapa}) falhou: ${motivo}. Sigo para a próxima.`;
/** @param {number} i @param {number} total @param {string} mapa @param {number} pct @param {string} fase */
export const PROGRESSO = (i, total, mapa, pct, fase) => `§6Arenas de duelo §f${i}/${total} §7· ${mapa} · ${fase}${pct ? ` §f${pct}%` : ""}`;
/** @param {number} prontas @param {number} total @param {number[]} faltam @param {boolean} construindo @param {string} progresso */
export const STATUS_ARENAS = (prontas, total, faltam, construindo, progresso) =>
  `§7Arenas prontas: ${prontas === total ? "§a" : prontas ? "§e" : "§c"}${prontas}/${total}${faltam.length && faltam.length < total ? ` §7(faltam: ${faltam.join(", ")})` : ""}${construindo ? `\n§6Construindo agora: §f${progresso.replace(/§./g, "") || "preparando"}` : ""}`;
export const BOTAO_RECONSTRUIR = "Reconstruir todas as arenas";
/** @param {number} n */
export const BOTAO_CONSTRUIR_FALTAM = (n) => `Construir as que faltam (${n})`;
/** @param {number} n */
export const CONFIRMA_FALTAM = (n) => `Construir as ${n} arena(s) que faltam? Leva alguns minutos; os duelos podem continuar nas arenas prontas, e cada arena nova já vale assim que fica pronta.`;
export const BOTAO_DESTRAVAR = "Destravar a construção (se ficou presa)";
export const DESTRAVADO = "Construção destravada. Pode mandar construir de novo.";
/** @param {string} m */
export const CONSTRUCAO_FALHOU = (m) => `§cA construção das arenas falhou: ${m}`;
export const SEM_DIMENSAO = "A dimensão de duelos não existe neste mundo (o servidor precisa reiniciar com o pacote atualizado).";
export const OCUPADO = "Há duelos, espectadores ou uma construção em andamento. Tente depois.";
