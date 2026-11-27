// @ts-check
// A "cela do novato": para quem chegou agora, o Menu do Vulpus vira um painel de missões em tema de prisão (menu.js abre isto no lugar do
// menu inteiro enquanto a pessoa está trancada). Cada missão leva à parte do jogo onde ela se cumpre; "Pular tutorial" abre a cela na hora, sem Caudas.
// O portal de saída e o /rtp ficam fechados enquanto a cela estiver trancada (rtp.js, via core/tutorial_gate.js). Quem manda é novato.js.
import { Lista, confirmar } from "../core/forms.js";
import { barra } from "../glyphs.js";
import * as textos from "../textos/novato.js";
import { menuCaudas } from "./caudas.js";
import { menuCasas } from "./casas.js";
import { menuCla } from "./clas.js";
import { emTutorial, pularTutorial, situacao } from "./novato.js";
import { irSpawn } from "./spawn.js";

/** @typedef {import("@minecraft/server").Player} Player */

/**
 * Painel de missões da cela. Chamado no lugar do menu principal enquanto `emTutorial(player)`.
 * @param {Player} player
 */
export async function abrirCela(player) {
  const s = situacao(player);
  if (!emTutorial(player)) return; // a conferência acabou de abrir a cela: o menu normal volta na próxima abertura
  const aqui = () => abrirCela(player);
  const lista = new Lista(textos.CELA_TITULO).texto(
    [textos.CELA_CORPO(barra(s.feitas / s.total, 10), s.feitas, s.total, s.caudas), "", ...(s.proxima ? [textos.CELA_DICA(s.proxima.dica)] : [])].join("\n"),
  );
  /** Ações das missões que levam a uma parte do menu; as outras mostram a dica. @type {Record<string, (p: Player) => any>} */
  const levam = {
    diaria: (p) => menuCaudas(p, aqui),
    casa: (p) => menuCasas(p, aqui),
    cla: (p) => menuCla(p, aqui),
  };
  for (const m of s.lista) {
    lista.botao(textos.CELA_BOTAO_MISSAO(m.nome, m.feita), undefined, async (p) => {
      if (!m.feita && levam[m.id]) return levam[m.id](p);
      await new Lista(m.nome).texto(m.feita ? "§aMissão cumprida!" : textos.CELA_DICA(m.dica)).botao(textos.CELA_VOLTAR, undefined, aqui).abrir(p);
    });
  }
  lista.botao(textos.CELA_BOTAO_SPAWN, undefined, irSpawn);
  lista.botao(textos.CELA_BOTAO_PULAR, undefined, async (p) => {
    const sim = await confirmar(p, { titulo: textos.CELA_PULAR_TITULO, texto: textos.CELA_PULAR_TEXTO });
    if (sim) pularTutorial(p);
    else await aqui();
  });
  await lista.abrir(player);
}
