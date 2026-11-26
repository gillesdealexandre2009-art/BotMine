// @ts-check
// Menu da Introdução (Dono): tudo com botões. Ir e voltar, marcar cada zona (Ponto 1, Ponto 2 e Saída) como CÍRCULO (onde você está + raio) ou como CAIXA
// (dois cantos "aqui", ou digitando x y z e x2 y2 z2), ir até a zona, apagar, testar, ligar e ver a situação. Regras das zonas em intro_zonas.js.
import { ICONES } from "../config.js";
import { ehDono } from "../core/dono.js";
import { Lista, perguntar } from "../core/forms.js";
import { erro, formatarCoords, msg } from "../core/util.js";
import { SO_DONO } from "../textos/dono.js";
import * as textos from "../textos/intro.js";
import {
  NOMES_ZONA, RAIO_PADRAO, apagarZona, desligarIntro, introEstaLigada, irParaIntro, irParaZona, ligarIntro, marcarCaixa, marcarZona, naIntro, sairDaIntro, statusIntro,
  testarDefinitivo, testarIntro, zonaIntro,
} from "./intro_dimensao.js";
import * as Z from "./intro_zonas.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("./intro_dimensao.js").NomeZona} NomeZona */

const FALAS_ZONA = Object.freeze({ ponto1: textos.FALA_PONTO1, ponto2: textos.FALA_PONTO2, saida: textos.FALA_SAIDA });
/** O canto 1 guardado de cada pessoa, por zona (some quando a pessoa sai do jogo ou o servidor reinicia: é só um passo a meio caminho). @type {Map<string, { nome: NomeZona, x: number, y: number, z: number }>} */
const canto1 = new Map();

/** @param {Player} p */
function soDono(p) {
  if (ehDono(p)) return true;
  erro(p, SO_DONO);
  return false;
}

/** @param {Player} p */
const aqui = (p) => ({ x: Math.floor(p.location.x), y: Math.floor(p.location.y), z: Math.floor(p.location.z) });

/** @param {Player} p @param {NomeZona} nome @param {() => any} voltar */
async function menuZona(p, nome, voltar) {
  if (!soDono(p)) return;
  const de = () => menuZona(p, nome, voltar);
  const z = zonaIntro(nome);
  const rotulo = NOMES_ZONA[nome];
  const lista = new Lista(textos.ZONA_TITULO(rotulo)).texto(textos.ZONA_CORPO(rotulo, Z.descreverZona(z, formatarCoords), FALAS_ZONA[nome]));
  lista.botao(textos.BOTAO_CIRCULO, ICONES.spawn, async (q) => {
    if (!soDono(q)) return;
    if (!naIntro(q)) erro(q, textos.SO_NA_DIM);
    else {
      const atual = z && !Z.eCaixa(z) ? z.r : RAIO_PADRAO[nome];
      const r = await perguntar(q, textos.BOTAO_CIRCULO, [{ tipo: "numero", rotulo: textos.ROTULO_RAIO, padrao: atual, min: Z.RAIO_MIN, max: Z.RAIO_MAX }]);
      if (r) marcarZona(q, nome, Math.round(Number(r[0])));
    }
    await de();
  });
  lista.botao(textos.BOTAO_CANTO1, ICONES.nova, async (q) => {
    if (!soDono(q)) return;
    if (!naIntro(q)) erro(q, textos.SO_NA_DIM);
    else {
      const c = aqui(q);
      canto1.set(q.id, { nome, ...c });
      msg(q, textos.CANTO1_GUARDADO(formatarCoords(c)));
    }
    await de();
  });
  lista.botao(textos.BOTAO_CANTO2, ICONES.nova, async (q) => {
    if (!soDono(q)) return;
    const c1 = canto1.get(q.id);
    if (!c1 || c1.nome !== nome || !naIntro(q)) erro(q, textos.SEM_CANTO1);
    else {
      marcarCaixa(q, nome, c1, aqui(q));
      canto1.delete(q.id);
    }
    await de();
  });
  lista.botao(textos.BOTAO_DIGITAR, ICONES.regras, async (q) => {
    if (!soDono(q)) return;
    const c = aqui(q);
    const padrao = z && Z.eCaixa(z) ? [`${z.x1} ${z.y1} ${z.z1}`, `${z.x2} ${z.y2} ${z.z2}`] : [`${c.x} ${c.y} ${c.z}`, `${c.x} ${c.y + 3} ${c.z}`];
    const r = await perguntar(q, textos.BOTAO_DIGITAR, [
      { tipo: "texto", rotulo: textos.ROTULO_CANTO1, padrao: padrao[0] },
      { tipo: "texto", rotulo: textos.ROTULO_CANTO2, padrao: padrao[1] },
    ]);
    if (r) {
      const a = Z.lerCanto(String(r[0])), b = Z.lerCanto(String(r[1]));
      if (!a || !b) erro(q, textos.COORD_INVALIDA);
      else marcarCaixa(q, nome, a, b);
    }
    await de();
  });
  if (z) {
    lista.botao(textos.BOTAO_IR_ZONA, ICONES.tpa, async (q) => {
      if (soDono(q)) irParaZona(q, nome);
    });
    lista.botao(textos.BOTAO_APAGAR_ZONA, ICONES.apagar, async (q) => {
      if (soDono(q)) apagarZona(q, nome);
      await de();
    });
  }
  await lista.voltar(voltar).abrir(p);
}

/** @param {Player} player @param {() => any} [voltar] */
export async function menuIntro(player, voltar) {
  if (!soDono(player)) return;
  const de = () => menuIntro(player, voltar);
  /** @param {(p: Player) => any} fn */
  const eVolta = (fn) => async (/** @type {Player} */ p) => {
    if (!soDono(p)) return;
    await fn(p);
    await de();
  };
  const lista = new Lista(textos.MENU_TITULO).texto(textos.MENU_CORPO);
  lista.botao(naIntro(player) ? textos.BOTAO_SAIR : textos.BOTAO_IR, ICONES.spawn, async (p) => {
    if (!soDono(p)) return;
    if (naIntro(p)) sairDaIntro(p);
    else irParaIntro(p);
  });
  for (const nome of /** @type {const} */ (["ponto1", "ponto2", "saida"])) {
    lista.botao(textos.BOTAO_ZONA(NOMES_ZONA[nome], Z.descreverZona(zonaIntro(nome), formatarCoords)), ICONES.mundo, (p) => menuZona(p, nome, de));
  }
  lista.botao(textos.BOTAO_TESTAR, ICONES.tempo, async (p) => {
    if (soDono(p)) testarIntro(p);
  });
  lista.botao(textos.BOTAO_DEFINITIVO, ICONES.jogador, async (p) => {
    if (soDono(p)) testarDefinitivo(p);
  });
  lista.botao(textos.BOTAO_STATUS, ICONES.historico, eVolta((p) => statusIntro(p)));
  lista.botao(introEstaLigada() ? textos.BOTAO_DESLIGAR : textos.BOTAO_LIGAR, introEstaLigada() ? ICONES.nao : ICONES.sim, eVolta((p) => (introEstaLigada() ? desligarIntro(p) : ligarIntro(p))));
  await lista.voltar(voltar).abrir(player);
}
