// Mundo falso compartilhado pelos stubs e pelo teste.
export function novoSim() {
  const sim = {
    props: new Map(), // propriedades dinâmicas do mundo (persistem entre "reinícios" do módulo)
    jogadores: new Map(), // id -> dados do jogador (Caudas...)
    persistidoCaudas: new Map(), // o que já foi "gravado em disco" (descarregarJogadores)
    flushes: 0,
    online: new Map(), // id -> player falso
    pets: new Map(), // id -> dados de pet
    estruturas: new Map(), // nome -> item guardado
    armazemPronto: true,
    falhaGuardar: false,
    guardarLanca: false,
    cfg: {
      duelosApostasLigado: true, duelosApostaItensLigado: true, duelosApostaCaudasMin: 10, duelosApostaCaudasMax: 5000, duelosApostaTaxaPct: 0,
      duelosApostaNivelMin: 5, duelosApostaIdadeHoras: 24, duelosApostaMaxPorHora: 3,
      duelosApostaHorasJogoMin: 5, duelosApostaMaxDiaDupla: 6, duelosApostaTetoDiaJogador: 20000, duelosApostaTetoDiaDupla: 10000,
      duelosApostaFluxoDiaDupla: 5000, duelosApostaStaffPode: false, duelosApostaGraceSeg: 60,
    },
    staff: new Set(), // ids que contam como staff (ehStaff)
    niveis: new Map(), // id -> nível
    mensagens: [], // { para, texto }
    erros: [],
    log: [], // log da equipe
    intervalos: [],
    ouvintes: { playerSpawn: [], worldLoad: [] },
    escolhas: [], // índices clicados em Lista.abrir
    confirmacoes: [], // respostas de confirmar()
    respostas: [], // respostas de perguntar()
    ocupados: new Set(),
  };
  return sim;
}

export function itemFalso(typeId, amount = 1, extra = {}) {
  const props = new Map(extra.props ?? []);
  const it = {
    typeId, amount, nameTag: extra.nameTag ?? "", lockMode: extra.lock ?? "none", keepOnDeath: extra.keep ?? false,
    maxAmount: extra.max ?? (/sword|helmet|chestplate|potion|shield|pickaxe|axe$/.test(typeId) ? 1 : 64),
    getLore: () => extra.lore ?? [],
    getComponent(nome) {
      if (nome === "minecraft:enchantable") return { getEnchantments: () => (extra.enc ?? []).map((e) => ({ type: { id: e.id }, level: e.nivel })) };
      if (nome === "minecraft:durability") return { damage: extra.dano ?? 0 };
      if (nome === "minecraft:potion" && extra.pocao) return { potionEffectType: { id: extra.pocao[0] }, potionDeliveryType: { id: extra.pocao[1] } };
      if (nome === "minecraft:inventory" && extra.conteudo) return { container: {} };
      return undefined;
    },
    getDynamicProperty: (k) => props.get(k),
    setDynamicProperty: (k, v) => { if (v === undefined) props.delete(k); else props.set(k, v); },
    isStackableWith: (o) => o.typeId === it.typeId && (o.nameTag ?? "") === (it.nameTag ?? "") && JSON.stringify(o.extra?.enc ?? []) === JSON.stringify(extra.enc ?? []) && (o.extra?.variante ?? "") === (extra.variante ?? ""),
    clone: () => itemFalso(typeId, it.amount, { ...extra, props: [...props] }),
    extra,
  };
  return it;
}

export function jogadorFalso(sim, id, nome, { caudas = 1000, nivel = 10, primeira = 1, itens = {}, modo = "Survival", tempo = 10 * 3600 } = {}) {
  const slots = new Array(36).fill(undefined);
  for (const [i, it] of Object.entries(itens)) slots[Number(i)] = it;
  const container = {
    size: 36,
    getItem: (i) => slots[i],
    setItem: (i, it) => { slots[i] = it; },
    get emptySlotsCount() { return slots.filter((x) => !x).length; },
    firstEmptySlot: () => { const i = slots.findIndex((x) => !x); return i < 0 ? undefined : i; },
    slots,
  };
  const p = { id, name: nome, isValid: true, modo, inv: container, getGameMode: () => p.modo, getComponent: (n) => (n === "minecraft:inventory" ? { container } : undefined) };
  sim.jogadores.set(id, { caudas, primeira, nome, tempo });
  sim.persistidoCaudas.set(id, caudas);
  sim.niveis.set(id, nivel);
  sim.online.set(id, p);
  return p;
}
