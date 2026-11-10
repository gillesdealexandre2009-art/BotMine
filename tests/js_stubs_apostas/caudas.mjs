const sim = () => globalThis.__sim;
export const SALDO_MAXIMO = 1_000_000_000;
const dados = (alvo) => sim().jogadores.get(typeof alvo === "string" ? alvo : alvo.id);
export const saldo = (alvo) => dados(alvo).caudas;
export function adicionarCaudas(alvo, valor) {
  const d = dados(alvo);
  d.caudas = Math.max(0, d.caudas + Math.trunc(valor));
  return d.caudas;
}
