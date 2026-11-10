const mundo = () => globalThis.__m;
export const lerMundo = (chave, padrao) => (mundo().props.has(chave) ? JSON.parse(mundo().props.get(chave)) : padrao);
export function salvarMundo(chave, valor) {
  if (valor === undefined) mundo().props.delete(chave);
  else mundo().props.set(chave, JSON.stringify(valor));
  return true;
}
