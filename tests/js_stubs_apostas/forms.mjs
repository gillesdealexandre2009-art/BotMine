const sim = () => globalThis.__sim;
export class Lista {
  constructor(titulo) { this.titulo = titulo; this.botoes = []; }
  texto() { return this; }
  botao(texto, icone, acao) { this.botoes.push({ texto, acao }); return this; }
  voltar() { return this; }
  async abrir(player) {
    sim().ultimaLista = this;
    const i = sim().escolhas.shift();
    if (i === undefined || !this.botoes[i]) return false;
    await this.botoes[i].acao?.(player);
    return true;
  }
}
export async function confirmar(p, o) {
  const h = sim().aoConfirmar; // gancho: roda outro fluxo (outra pessoa da staff) enquanto este formulário está "aberto"
  if (h) { sim().aoConfirmar = undefined; await h(p, o); }
  const r = sim().confirmacoes.shift();
  return r === undefined ? true : r;
}
export async function perguntar() {
  return sim().respostas.shift();
}
