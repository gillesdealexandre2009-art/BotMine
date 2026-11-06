// @ts-check
// GERADO por tools/gerar_decor_kitsune.py (não edite à mão: mude tools/decor_modelos.py e rode o gerador).
// Catálogo da LOJA DECORATIVA dos Kitsunes: só blocos de enfeite, comprados com Caudas; a loja não compra de volta.

/**
 * @typedef {object} ItemDecor
 * @property {string} id       identificador do bloco
 * @property {string} nome     nome em português
 * @property {number} preco    Caudas por unidade
 * @property {string} icone    textura do ícone (3D) usada nos botões
 * @property {string} dica     frase curta de apresentação
 * @property {number} luz      luz emitida (0 = nenhuma)
 */

/** @type {readonly ItemDecor[]} */
export const CATALOGO_DECOR = Object.freeze([
  { id: "vulpus:decor_lanterna_papel", nome: "Lanterna de Papel", preco: 180, icone: "textures/vulpus/decor/lanterna_papel", dica: "Brilho quente de festival.", luz: 12 },
  { id: "vulpus:decor_toro_pedra", nome: "Lanterna de Pedra", preco: 260, icone: "textures/vulpus/decor/toro_pedra", dica: "Pedra com musgo e luz de vela.", luz: 13 },
  { id: "vulpus:decor_fogo_fatuo_pote", nome: "Pote de Fogo-fátuo", preco: 320, icone: "textures/vulpus/decor/fogo_fatuo_pote", dica: "Uma chama azul que não queima.", luz: 10 },
  { id: "vulpus:decor_candeeiro_raposa", nome: "Candeeiro de Raposa", preco: 240, icone: "textures/vulpus/decor/candeeiro_raposa", dica: "A cabeça da raposa brilha por dentro.", luz: 12 },
  { id: "vulpus:decor_estatua_raposa", nome: "Estátua da Kitsune", preco: 1800, icone: "textures/vulpus/decor/estatua_raposa", dica: "Guardiã de pedra com babador vermelho.", luz: 0 },
  { id: "vulpus:decor_pelucia_kitsune", nome: "Pelúcia Kitsune", preco: 420, icone: "textures/vulpus/decor/pelucia_kitsune", dica: "Fofa, macia e muito sua.", luz: 0 },
  { id: "vulpus:decor_torii_mini", nome: "Mini Torii", preco: 700, icone: "textures/vulpus/decor/torii_mini", dica: "Um portal para passar pensando.", luz: 0 },
  { id: "vulpus:decor_bonsai_sakura", nome: "Bonsai de Sakura", preco: 520, icone: "textures/vulpus/decor/bonsai_sakura", dica: "Pétalas rosa o ano todo.", luz: 0 },
  { id: "vulpus:decor_luminaria_lua", nome: "Luminária da Lua", preco: 340, icone: "textures/vulpus/decor/luminaria_lua", dica: "Uma lua crescente só sua.", luz: 14 },
  { id: "vulpus:decor_lampiao_sakura", nome: "Lampião de Sakura", preco: 280, icone: "textures/vulpus/decor/lampiao_sakura", dica: "Luz rosada para a rua da sua base.", luz: 12 },
  { id: "vulpus:decor_sino_vento", nome: "Sino de Vento", preco: 200, icone: "textures/vulpus/decor/sino_vento", dica: "Tilinta com o vento (sem som, por enquanto).", luz: 0 },
  { id: "vulpus:decor_biombo_shoji", nome: "Biombo Shoji", preco: 380, icone: "textures/vulpus/decor/biombo_shoji", dica: "Papel de arroz com ramo de sakura e lua.", luz: 0 },
  { id: "vulpus:decor_tatame", nome: "Tatame", preco: 120, icone: "textures/vulpus/decor/tatame", dica: "Pisos tradicionais.", luz: 0 },
  { id: "vulpus:decor_tapete_ondas", nome: "Tapete de Ondas", preco: 140, icone: "textures/vulpus/decor/tapete_ondas", dica: "Padrão tradicional de ondas.", luz: 0 },
  { id: "vulpus:decor_tapete_sakura", nome: "Tapete de Pétalas", preco: 160, icone: "textures/vulpus/decor/tapete_sakura", dica: "Pétalas caídas para sempre.", luz: 0 },
  { id: "vulpus:decor_mesa_baixa", nome: "Mesa Baixa de Chá", preco: 360, icone: "textures/vulpus/decor/mesa_baixa", dica: "Com bule, xícara e dango.", luz: 0 },
  { id: "vulpus:decor_almofada_rosa", nome: "Almofada Rosa", preco: 100, icone: "textures/vulpus/decor/almofada_rosa", dica: "Zabuton macio para sentar.", luz: 0 },
  { id: "vulpus:decor_almofada_lilas", nome: "Almofada Lilás", preco: 100, icone: "textures/vulpus/decor/almofada_lilas", dica: "Zabuton macio para sentar.", luz: 0 },
  { id: "vulpus:decor_almofada_laranja", nome: "Almofada Laranja", preco: 100, icone: "textures/vulpus/decor/almofada_laranja", dica: "Zabuton macio para sentar.", luz: 0 },
  { id: "vulpus:decor_jardim_zen", nome: "Jardim Zen", preco: 460, icone: "textures/vulpus/decor/jardim_zen", dica: "Areia rastelada e pedras com musgo.", luz: 0 },
  { id: "vulpus:decor_tigela_lotus", nome: "Tigela de Lótus", preco: 300, icone: "textures/vulpus/decor/tigela_lotus", dica: "Água calma e uma flor de lótus.", luz: 0 },
  { id: "vulpus:decor_caixa_oferendas", nome: "Caixa de Oferendas", preco: 380, icone: "textures/vulpus/decor/caixa_oferendas", dica: "Para jogar uma moedinha e fazer um pedido.", luz: 0 },
  { id: "vulpus:decor_pergaminho_kitsune", nome: "Pergaminho Kitsune", preco: 260, icone: "textures/vulpus/decor/pergaminho_kitsune", dica: "Uma raposa a nanquim.", luz: 0 },
  { id: "vulpus:decor_espelho_lunar", nome: "Espelho Lunar", preco: 420, icone: "textures/vulpus/decor/espelho_lunar", dica: "Reflete a luz da lua.", luz: 0 },
  { id: "vulpus:decor_cristal_lua", nome: "Cristal da Lua", preco: 900, icone: "textures/vulpus/decor/cristal_lua", dica: "Brilha em lilás, de dia e de noite.", luz: 14 },
  { id: "vulpus:decor_cauda_fofa", nome: "Cauda Fofa", preco: 480, icone: "textures/vulpus/decor/cauda_fofa", dica: "A cauda da Kiza, em tamanho gigante.", luz: 0 },
  { id: "vulpus:decor_dango_prato", nome: "Dango e Mochi", preco: 150, icone: "textures/vulpus/decor/dango_prato", dica: "Doce de festival, só de enfeite.", luz: 0 },
  { id: "vulpus:decor_shimenawa", nome: "Shimenawa", preco: 220, icone: "textures/vulpus/decor/shimenawa", dica: "Corda sagrada com papéis shide.", luz: 0 },
  { id: "vulpus:decor_banco_jardim", nome: "Banco de Jardim", preco: 320, icone: "textures/vulpus/decor/banco_jardim", dica: "Um lugar para ver as pétalas cair.", luz: 0 },
  { id: "vulpus:decor_painel_bambu", nome: "Painel de Bambu", preco: 200, icone: "textures/vulpus/decor/painel_bambu", dica: "Divisória de bambu amarrada.", luz: 0 },
  { id: "vulpus:decor_vaso_flores", nome: "Vaso de Flores", preco: 180, icone: "textures/vulpus/decor/vaso_flores", dica: "Flores frescas que nunca murcham.", luz: 0 },
  { id: "vulpus:decor_pagode_mini", nome: "Mini Pagode", preco: 950, icone: "textures/vulpus/decor/pagode_mini", dica: "Três andares de telhado.", luz: 0 },
  { id: "vulpus:decor_pedra_jardim", nome: "Pedra de Passagem", preco: 90, icone: "textures/vulpus/decor/pedra_jardim", dica: "Pedra com musgo para o caminho.", luz: 0 },
  { id: "vulpus:decor_ponte_arco", nome: "Ponte Arqueada", preco: 450, icone: "textures/vulpus/decor/ponte_arco", dica: "Para atravessar o laguinho com estilo.", luz: 0 },
  { id: "vulpus:decor_banco_praca", nome: "Banco de Praça", preco: 520, icone: "textures/vulpus/decor/banco_praca", dica: "Grande, de ferro e madeira, para a praça toda sentar.", luz: 0 },
  { id: "vulpus:decor_poste_praca", nome: "Poste de Praça", preco: 360, icone: "textures/vulpus/decor/poste_praca", dica: "Uma luz quente para a rua da sua base.", luz: 14 },
  { id: "vulpus:decor_jardineira", nome: "Jardineira", preco: 240, icone: "textures/vulpus/decor/jardineira", dica: "Flores para dar vida ao canteiro.", luz: 0 },
  { id: "vulpus:decor_mesa_piquenique", nome: "Mesa de Piquenique", preco: 480, icone: "textures/vulpus/decor/mesa_piquenique", dica: "Toalha vermelha e um bule no meio.", luz: 0 },
]);
