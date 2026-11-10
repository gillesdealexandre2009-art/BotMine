const sim = () => globalThis.__sim;
export const config = () => sim().cfg;
export const lerMundo = (chave, padrao) => (sim().props.has(chave) ? JSON.parse(sim().props.get(chave)) : padrao);
export function salvarMundo(chave, valor) {
  const s = sim();
  if (s.falhaSalvar) return false;
  if (s.falhaChaves && s.falhaChaves.test(chave)) { // só para as chaves que casam: deixa passar as primeiras N gravações e depois falha
    if ((s.falhaPermitidas ?? 0) > 0) s.falhaPermitidas--;
    else return false;
  }
  if (valor === undefined) sim().props.delete(chave);
  else sim().props.set(chave, JSON.stringify(valor));
  return true;
}
export const dadosJogador = (alvo) => sim().jogadores.get(typeof alvo === "string" ? alvo : alvo.id);
export function descarregarJogadores() {
  sim().flushes++;
  for (const [id, d] of sim().jogadores) sim().persistidoCaudas.set(id, d.caudas);
}
