// Armazém falso: mesma interface do leilao_armazem.js (guardar/entregar/existe/armazemPronto/apagarEstrutura).
// Interruptores do mundo falso (globalThis.__sim): armazemPronto, falhaGuardar, guardarLanca, falhaNaChamada,
//   naoApagaEstrutura (a entrega acontece, mas a estrutura NÃO é apagada: simula a queda entre mover o item e apagar),
//   marcaPerdida (o item volta do armazém SEM propriedades dinâmicas: simula o servidor em que a marca não sobrevive).
const sim = () => globalThis.__sim;
export const nomeEstrutura = (id) => `vulpus:ah_${id}`;
export const armazemPronto = () => sim().armazemPronto;
export const existe = (nome) => sim().estruturas.has(nome);

export function apagarEstrutura(nome) {
  if (sim().falhaApagar) return false;
  sim().estruturas.delete(nome);
  return true;
}

export function guardar(player, slot, nome, conferir) {
  const s = sim();
  s.chamadasGuardar = (s.chamadasGuardar ?? 0) + 1;
  if (!s.armazemPronto || s.falhaGuardar || s.falhaNaChamada === s.chamadasGuardar) return false;
  if (s.guardarLanca) throw new Error("explodiu ao guardar");
  const item = player.inv.getItem(slot);
  if (!item || !conferir(item) || s.estruturas.has(nome)) return false;
  s.estruturas.set(nome, item);
  player.inv.setItem(slot, undefined);
  return true;
}

export function entregar(player, nome, esperado) {
  const s = sim();
  if (player.inv.emptySlotsCount < 1) return "sem_espaco";
  if (!s.armazemPronto) return "indisponivel";
  const item = s.estruturas.get(nome);
  if (!item) return "divergente";
  if (item.typeId !== esperado.t || item.amount !== esperado.q || (item.nameTag ?? "") !== (esperado.n ?? "")) return "divergente";
  let entregue = item;
  if (s.marcaPerdida) {
    entregue = item.clone();
    entregue.setDynamicProperty("vulpus:ap", undefined);
  }
  player.inv.setItem(player.inv.firstEmptySlot(), entregue);
  if (!s.naoApagaEstrutura) s.estruturas.delete(nome);
  return "ok";
}
