// Quem é staff no mundo falso (globalThis.__sim.staff = Set de ids).
export const ehStaff = (p) => globalThis.__sim.staff?.has(p.id) ?? false;
