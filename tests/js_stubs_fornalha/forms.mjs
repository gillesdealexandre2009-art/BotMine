// Formulários falsos: o teste roteiriza os cliques em globalThis.__f.roteiro (lista de { clicar: índice, antes?: fn } ou "fechar").
const M = () => globalThis.__f;

export class Lista {
  constructor(titulo = "") { this.titulo = titulo; this.botoes = []; this._voltar = undefined; }
  texto() { return this; }
  botao(texto, icone, acao) { this.botoes.push({ texto, acao }); return this; }
  voltar(acao) { this._voltar = acao; return this; }
  async abrir(player) {
    const passo = M().roteiro.shift();
    if (!passo || passo === "fechar") return false;
    if (passo.antes) passo.antes();
    const b = this.botoes[passo.clicar];
    if (!b) throw new Error(`botão ${passo.clicar} não existe em "${this.titulo}" (${this.botoes.map((x) => x.texto).join(" | ")})`);
    if (b.acao) await b.acao(player);
    return true;
  }
}
export async function perguntar(player, titulo, campos) {
  const r = M().respostas.shift();
  return r === undefined ? undefined : r;
}
