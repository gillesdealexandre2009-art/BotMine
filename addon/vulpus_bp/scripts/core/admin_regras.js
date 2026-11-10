// @ts-check
// Regras puras do painel de Administração (sem nada do Minecraft): nível de acesso e itens visíveis. Testável em Node puro.

/** Nível de acesso: quanto maior, mais pode. */
export const NIVEL = Object.freeze({ nenhum: 0, helper: 1, helper_header: 2, staff: 3, staff_header: 4, admin: 5, dono: 6 });

const POR_CARGO = Object.freeze({ admin: NIVEL.admin, staff_header: NIVEL.staff_header, staff: NIVEL.staff, helper_header: NIVEL.helper_header, helper: NIVEL.helper });

/**
 * @param {{ dono: boolean, cargo: string | null, ehStaff: boolean }} e
 * @returns {number}
 */
export function nivelPor({ dono, cargo, ehStaff }) {
  if (dono) return NIVEL.dono;
  if (cargo && Object.hasOwn(POR_CARGO, cargo)) return POR_CARGO[/** @type {keyof typeof POR_CARGO} */ (cargo)];
  return ehStaff ? NIVEL.staff : NIVEL.nenhum; // operador sem cargo conta como Staff
}

/**
 * Itens que o nível pode ver (item sem permissão não aparece). Máximo 9 por Hub (o slot 9 é o "Voltar").
 * @template {{ minimo: number }} T
 * @param {T[]} itens
 * @param {number} nivel
 * @returns {T[]}
 */
export function visiveis(itens, nivel) {
  const v = itens.filter((i) => nivel >= i.minimo);
  if (v.length > 9) throw new Error(`Hub com ${v.length} itens (máximo 9).`);
  return v;
}

/** @param {number} nivel */
export const nomeNivel = (nivel) => ["—", "Helper", "Header Helper", "Staff", "Header Staff", "Admin", "Dono"][nivel] ?? "—";
