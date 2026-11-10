const M = () => globalThis.__f;
export const msg = (p, t) => M().mensagens.push({ para: p?.id, texto: String(t) });
export const ok = (p, t) => M().mensagens.push({ para: p?.id, texto: String(t) });
export const erro = (p, t) => M().mensagens.push({ para: p?.id, texto: String(t) });
export const registrarErro = (ctx, e) => M().erros.push(`${ctx}: ${e}`);
export function rodarSeguro(p, nome, fn) {
  M().promessas.push(Promise.resolve().then(() => fn(p)).catch((e) => M().erros.push(`${nome}: ${e}`)));
}
