"""Inimigos do andar 6: O Fim (lidos por inimigos_dados.py). Câmaras de pedra do End onde mora o Herdeiro do Dragão. O andar só abre para quem
matou o Ender Dragon; a armadura do Dragão nasce das Escamas que o chefe solta."""

OBSIDIANA = (24, 18, 36)
OBSIDIANA2 = (44, 32, 66)
ROXO = (110, 60, 190)
ROXO_ESC = (58, 28, 104)
MAGENTA = (208, 72, 232)
OSSO = (232, 224, 200)
PEDRA_FIM = (222, 218, 160)
PEDRA_FIM2 = (180, 176, 120)
PURPURA = (150, 100, 160)
PURPURA_ESC = (100, 60, 112)
VERDE_FIM = (40, 200, 168)

INIMIGOS = [
    {
        # andarilho alto e fino que some e reaparece (parente distante dos Endermen)
        "id": "andarilho_vazio", "nome": "Andarilho do Vazio", "andar": 6, "papel": "comum", "rig": "biped",
        "m": {"cabeca": (6, 6, 6), "corpo": (6, 12, 4), "braco": (2, 14, 2), "perna": (2, 15, 2)},
        "pint": {
            "cabeca": {"cor": OBSIDIANA, "cor2": OBSIDIANA2, "estilo": "liso"},
            "corpo": {"cor": OBSIDIANA, "cor2": OBSIDIANA2, "estilo": "pelo"},
            "braco": {"cor": OBSIDIANA2, "cor2": OBSIDIANA, "estilo": "liso"},
            "perna": {"cor": OBSIDIANA, "cor2": OBSIDIANA2, "estilo": "liso"},
        },
        "olhos": {"cor": MAGENTA, "larg": 2, "alt": 1, "sep": 3, "y": 0.45, "boca": (12, 8, 20)},
        "stats": {"vida": 150, "dano": 12, "vel": 0.3, "kb": 0.6},
        "caixa": (0.6, 2.9), "xp": 22, "caudas": 6, "grupo": 3, "hab": [{"t": "teleporte", "cd": 10}, {"t": "investida", "cd": 9}], "ovo": OBSIDIANA2,
    },
    {
        # torre de purpúrea que dispara e fica no lugar (parente dos Shulkers)
        "id": "sentinela_purpura", "nome": "Sentinela de Purpúrea", "andar": 6, "papel": "comum", "rig": "bloco",
        "m": {"corpo": (9, 8, 9), "cabeca": (6, 5, 6), "braco": (3, 7, 3), "base": 4},
        "pint": {
            "corpo": {"cor": PURPURA, "cor2": PURPURA_ESC, "estilo": "rocha"},
            "cabeca": {"cor": PEDRA_FIM, "cor2": PEDRA_FIM2, "estilo": "rocha"},
            "braco": {"cor": PURPURA_ESC, "cor2": PURPURA, "estilo": "rocha"},
            "base": {"cor": OBSIDIANA2, "cor2": OBSIDIANA, "estilo": "rocha"},
        },
        "olhos": {"cor": MAGENTA, "larg": 1, "alt": 1, "sep": 3, "y": 0.5},
        "stats": {"vida": 180, "dano": 10, "vel": 0.2, "kb": 1.0},
        "caixa": (1.2, 1.6), "xp": 24, "caudas": 6, "grupo": 2, "hab": [{"t": "feixe", "cd": 7}, {"t": "escudo", "cd": 20}], "ovo": PURPURA,
    },
    {
        # filhote de dragão que voa em círculos e cospe
        "id": "filhote_dragao", "nome": "Filhote de Dragão", "andar": 6, "papel": "comum", "rig": "flutuante", "voa": True,
        "m": {"corpo": (8, 6, 12), "alto": 10},
        "pint": {"corpo": {"cor": OBSIDIANA2, "cor2": ROXO_ESC, "estilo": "pelo"}},
        "olhos": {"cor": MAGENTA, "larg": 1, "alt": 1, "sep": 4, "y": 0.4, "boca": (200, 60, 120), "presas": True},
        "stats": {"vida": 120, "dano": 11, "vel": 0.32},
        "caixa": (1.0, 0.9), "xp": 20, "caudas": 6, "grupo": 3, "hab": [{"t": "feixe", "cd": 8}, {"t": "investida", "cd": 10}], "ovo": ROXO_ESC,
    },
    {
        # cavaleiro de obsidiana: o elite do andar
        "id": "cavaleiro_fim", "nome": "Cavaleiro do Fim", "andar": 6, "papel": "elite", "rig": "biped",
        "m": {"cabeca": (7, 7, 7), "corpo": (9, 12, 5), "braco": (4, 12, 4), "perna": (4, 10, 4)},
        "pint": {
            "cabeca": {"cor": OBSIDIANA2, "cor2": OBSIDIANA, "estilo": "metal"},
            "corpo": {"cor": OBSIDIANA, "cor2": ROXO_ESC, "estilo": "metal"},
            "braco": {"cor": OBSIDIANA2, "cor2": ROXO_ESC, "estilo": "metal"},
            "perna": {"cor": OBSIDIANA, "cor2": OBSIDIANA2, "estilo": "metal"},
        },
        "olhos": {"cor": MAGENTA, "larg": 2, "alt": 1, "sep": 3, "y": 0.5},
        "extras": [("cabeca", (-4.5, 6, -1), (1.5, 6, 1.5), {"cor": OSSO, "cor2": PEDRA_FIM2, "estilo": "osso"}), ("cabeca", (3, 6, -1), (1.5, 6, 1.5), {"cor": OSSO, "cor2": PEDRA_FIM2, "estilo": "osso"})],
        "stats": {"vida": 420, "dano": 14, "vel": 0.27, "kb": 0.8},
        "caixa": (0.9, 2.6), "xp": 60, "caudas": 14, "grupo": 1, "loot": "elite", "hab": [], "ovo": OBSIDIANA2,
    },
    {
        # o Herdeiro do Dragão: o chefe do andar (dragão grande, de asas abertas)
        "id": "herdeiro_dragao", "nome": "Herdeiro do Dragão", "andar": 6, "papel": "boss", "rig": "quad", "escala": 2.6, "brilho": True,
        "m": {"corpo": (10, 8, 18), "cabeca": (8, 8, 9), "pata": (3, 8, 3)},
        "pint": {
            "corpo": {"cor": OBSIDIANA2, "cor2": ROXO_ESC, "estilo": "pelo", "brilho": True},
            "cabeca": {"cor": OBSIDIANA, "cor2": ROXO, "estilo": "pelo", "brilho": True},
            "pata": {"cor": OBSIDIANA, "estilo": "pelo"},
        },
        "olhos": {"cor": MAGENTA, "larg": 2, "alt": 1, "sep": 5, "y": 0.4, "boca": (60, 10, 80), "presas": True},
        "extras": [
            ("corpo", (-5.2, 8, -4), (0.8, 10, 12), {"cor": ROXO, "cor2": ROXO_ESC, "estilo": "brilho", "brilho": True}),  # asas
            ("corpo", (4.4, 8, -4), (0.8, 10, 12), {"cor": ROXO, "cor2": ROXO_ESC, "estilo": "brilho", "brilho": True}),
            ("cabeca", (-3.5, 8, 1), (1.5, 6, 1.5), {"cor": OSSO, "cor2": PEDRA_FIM2, "estilo": "osso"}),  # chifres
            ("cabeca", (2, 8, 1), (1.5, 6, 1.5), {"cor": OSSO, "cor2": PEDRA_FIM2, "estilo": "osso"}),
            ("corpo", (-1.5, 2, 9), (3, 4, 8), {"cor": OBSIDIANA2, "cor2": ROXO_ESC, "estilo": "pelo"}),  # cauda
            ("corpo", (-0.8, 3, 17), (1.6, 2, 6), {"cor": ROXO, "cor2": ROXO_ESC, "estilo": "brilho", "brilho": True}),
        ],
        "stats": {"vida": 3200, "dano": 16, "vel": 0.3, "kb": 1.0, "rush": 1.3},
        "caixa": (2.2, 2.8), "xp": 900, "caudas": 400, "grupo": 1, "loot": "boss", "hab": [], "ovo": MAGENTA,
    },
]
