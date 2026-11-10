const mundo = () => globalThis.__m;
export const msg = (p, t) => mundo().mensagens.push(String(t));
export const registrarErro = (ctx, e) => mundo().erros.push(`${ctx}: ${e}`);
export const som = () => {};
