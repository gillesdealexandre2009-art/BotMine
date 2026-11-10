export const registrarLogEquipe = (quem, acao, detalhe = "") => globalThis.__sim.log.push(`${quem} | ${acao} | ${detalhe}`);
