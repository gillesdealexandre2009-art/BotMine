// @ts-check
// Mobília em ESCALA REAL (fase A do diagnóstico, seção 19): conjuntos de várias peças que se colocam de uma vez e se desfazem juntas.
// Regras PURAS (sem o jogo): formas dos conjuntos, rotação e checagem de espaço. O módulo decor_conjuntos.js usa isto no mundo.
// Os conjuntos usam só blocos de decoração que JÁ EXISTEM (banco, mesa, almofada...): não criam arte nova.

/** Direções na ordem em que o olhar gira no sentido horário (yaw 0, 90, 180, 270 no Minecraft). */
const GIRO = ["south", "west", "north", "east"];

/**
 * Cada peça: posição local (dx, dz; o conjunto "olha" para +z = sul) e, se o bloco tem frente, para onde ela olha.
 * @typedef {{ dx: number, dz: number, bloco: string, olha?: string }} Peca
 * @type {Record<string, { nome: string, lugares: number, pecas: Peca[] }>}
 */
export const CONJUNTOS = {
  piquenique_compacto: {
    nome: "Piquenique compacto", lugares: 2,
    pecas: [
      { dx: 0, dz: 0, bloco: "vulpus:decor_banco_jardim", olha: "south" },
      { dx: 0, dz: 1, bloco: "vulpus:decor_mesa_piquenique" },
      { dx: 0, dz: 2, bloco: "vulpus:decor_banco_jardim", olha: "north" },
    ],
  },
  piquenique_familia: {
    nome: "Piquenique em família", lugares: 4,
    pecas: [0, 1].flatMap((dx) => [
      { dx, dz: 0, bloco: "vulpus:decor_banco_jardim", olha: "south" },
      { dx, dz: 1, bloco: "vulpus:decor_mesa_piquenique" },
      { dx, dz: 2, bloco: "vulpus:decor_banco_jardim", olha: "north" },
    ]),
  },
  cha_almofadas: {
    nome: "Chá com almofadas", lugares: 4,
    pecas: [
      { dx: 0, dz: 0, bloco: "vulpus:decor_mesa_baixa" },
      { dx: -1, dz: 0, bloco: "vulpus:decor_almofada_rosa", olha: "east" },
      { dx: 1, dz: 0, bloco: "vulpus:decor_almofada_lilas", olha: "west" },
      { dx: 0, dz: -1, bloco: "vulpus:decor_almofada_laranja", olha: "south" },
      { dx: 0, dz: 1, bloco: "vulpus:decor_almofada_rosa", olha: "north" },
    ],
  },
  praca: {
    nome: "Cantinho de praça", lugares: 3,
    pecas: [
      { dx: -2, dz: 0, bloco: "vulpus:decor_poste_praca" },
      { dx: -1, dz: 0, bloco: "vulpus:decor_banco_praca", olha: "south" },
      { dx: 0, dz: 0, bloco: "vulpus:decor_banco_praca", olha: "south" },
      { dx: 1, dz: 0, bloco: "vulpus:decor_banco_praca", olha: "south" },
      { dx: 2, dz: 0, bloco: "vulpus:decor_poste_praca" },
    ],
  },
};

/** Gira (dx, dz) em `passos` quartos de volta no sentido horário (olhando de cima). */
export function girar(/** @type {number} */ dx, /** @type {number} */ dz, /** @type {number} */ passos) {
  let x = dx, z = dz;
  for (let i = 0; i < (((passos % 4) + 4) % 4); i++) [x, z] = [-z, x];
  return { dx: x, dz: z };
}

export function girarDirecao(/** @type {string} */ dir, /** @type {number} */ passos) {
  const i = GIRO.indexOf(dir);
  return i < 0 ? dir : GIRO[(i + (((passos % 4) + 4) % 4)) % 4];
}

/** Quartos de volta para o conjunto "olhar" para onde a pessoa olha (yaw do Minecraft: 0 sul, 90 oeste, 180 norte, -90 leste). */
export function passosDoYaw(/** @type {number} */ yaw) {
  return Math.round((((yaw % 360) + 360) % 360) / 90) % 4;
}

/**
 * Onde cada peça cai. `origem` é o bloco de ar onde a primeira peça (dx 0, dz 0) é colocada.
 * @returns {{ x: number, y: number, z: number, bloco: string, olha?: string }[]}
 */
export function planejar(/** @type {string} */ id, /** @type {{x:number,y:number,z:number}} */ origem, /** @type {number} */ passos) {
  const c = CONJUNTOS[id];
  if (!c) return [];
  return c.pecas.map((p) => {
    const g = girar(p.dx, p.dz, passos);
    return { x: origem.x + g.dx, y: origem.y, z: origem.z + g.dz, bloco: p.bloco, ...(p.olha ? { olha: girarDirecao(p.olha, passos) } : {}) };
  });
}

/**
 * Confere o espaço: cada posição precisa estar livre (ar) e ter chão firme embaixo. `livre` e `firme` são consultas ao mundo.
 * @returns {{ ok: boolean, motivos: string[] }}
 */
export function conferirEspaco(
  /** @type {{x:number,y:number,z:number}[]} */ posicoes,
  /** @type {(x:number,y:number,z:number)=>boolean} */ livre,
  /** @type {(x:number,y:number,z:number)=>boolean} */ firme,
) {
  const motivos = [];
  for (const p of posicoes) {
    if (!livre(p.x, p.y, p.z)) motivos.push(`ocupado em ${p.x} ${p.y} ${p.z}`);
    else if (!firme(p.x, p.y - 1, p.z)) motivos.push(`sem chão firme embaixo de ${p.x} ${p.y} ${p.z}`);
  }
  return { ok: motivos.length === 0, motivos };
}
