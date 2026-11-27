// @ts-check
// Textos do equipamento exclusivo (Kitsune e Booster).

/** @param {number} n @param {"kitsune" | "booster"} familia */
export const VOLTOU_NETHERITE = (n, familia) =>
  `§cEssa peça é exclusiva de ${familia === "kitsune" ? "Kitsune" : "quem impulsiona o servidor (Booster)"} e você não tem o direito de usar. ` +
  `${n === 1 ? "Ela voltou" : `${n} peças voltaram`} a ser Netherite, com a mesma durabilidade e os mesmos encantamentos.`;

export const SO_KITSUNE = "§cA coleção Kitsune (e o upgrade Nove Caudas) é exclusiva de quem tem o selo Kitsune. A troca foi cancelada e nada foi consumido.";
