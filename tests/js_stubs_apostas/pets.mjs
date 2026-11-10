const sim = () => globalThis.__sim;
export const CUSTO_NIVEL = [6, 15, 30];
export const FRAGMENTOS = { comum: 2, incomum: 3, raro: 6, lendario: 15 };
export const NOMES = { raposa: ["Raposa", "raro"], gato: ["Gato", "comum"], coruja: ["Coruja", "comum"], rato: ["Rato", "comum"] };
export const petPorId = (id) => (NOMES[id] ? { id, nome: NOMES[id][0], rar: NOMES[id][1] } : undefined);
export function dadosPet(alvo) {
  const id = typeof alvo === "string" ? alvo : alvo.id;
  if (!sim().pets.has(id)) sim().pets.set(id, { own: {}, ativos: [], vitrine: "" });
  return sim().pets.get(id);
}
export const salvarPet = () => { sim().salvouPet = (sim().salvouPet ?? 0) + 1; };
export const esquecerPet = () => {};
