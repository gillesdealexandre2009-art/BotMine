const sim = () => globalThis.__sim;
const registrar = (p, texto) => sim().mensagens.push({ para: p?.id ?? null, texto: String(texto) });
export const msg = (p, t) => registrar(p, t);
export const ok = (p, t) => registrar(p, t);
export const erro = (p, t) => registrar(p, t);
export const registrarErro = (ctx, e) => sim().erros.push(`${ctx}: ${e}`);
