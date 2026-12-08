"""Migrações versionadas do banco. Nunca edite uma migração já publicada: crie a próxima."""

MIGRACOES: list[tuple[int, str]] = [
    (
        1,
        """
CREATE TABLE config_guild (
    guild_id INTEGER NOT NULL,
    chave    TEXT    NOT NULL,
    valor    TEXT    NOT NULL,
    PRIMARY KEY (guild_id, chave)
);

CREATE TABLE cargos_nivel (
    guild_id INTEGER NOT NULL,
    role_id  INTEGER NOT NULL,
    nivel    INTEGER NOT NULL CHECK (nivel BETWEEN 0 AND 3),
    PRIMARY KEY (guild_id, role_id)
);

CREATE TABLE cargos_xp (
    guild_id INTEGER NOT NULL,
    nivel_xp INTEGER NOT NULL,
    role_id  INTEGER NOT NULL,
    PRIMARY KEY (guild_id, nivel_xp)
);

CREATE TABLE painel_cargos (
    guild_id INTEGER NOT NULL,
    grupo    TEXT    NOT NULL,
    role_id  INTEGER NOT NULL,
    PRIMARY KEY (guild_id, role_id)
);

CREATE TABLE regras_canal (
    guild_id INTEGER NOT NULL,
    canal_id INTEGER NOT NULL,
    regra    TEXT    NOT NULL,
    valor    TEXT    NOT NULL DEFAULT '',
    PRIMARY KEY (guild_id, canal_id, regra)
);

CREATE TABLE perfis (
    guild_id       INTEGER NOT NULL,
    user_id        INTEGER NOT NULL,
    xp             INTEGER NOT NULL DEFAULT 0 CHECK (xp >= 0),
    saldo          INTEGER NOT NULL DEFAULT 0 CHECK (saldo >= 0),
    daily_ultimo   TEXT,
    daily_streak   INTEGER NOT NULL DEFAULT 0,
    casado_com     INTEGER,
    casado_desde   INTEGER,
    minecraft_uuid TEXT,            -- reservado para a futura ponte Discord <-> Minecraft
    criado_em      INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id)
);
CREATE INDEX idx_perfis_xp    ON perfis (guild_id, xp DESC);
CREATE INDEX idx_perfis_saldo ON perfis (guild_id, saldo DESC);

-- Livro-razão imutável: toda mudança de saldo deixa uma linha aqui.
CREATE TABLE transacoes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id   INTEGER NOT NULL,
    user_id    INTEGER NOT NULL,
    tipo       TEXT    NOT NULL,
    valor      INTEGER NOT NULL,     -- positivo = crédito, negativo = débito
    saldo_apos INTEGER NOT NULL,
    ref        TEXT,
    criado_em  INTEGER NOT NULL
);
CREATE INDEX idx_transacoes_user ON transacoes (guild_id, user_id, id DESC);
CREATE TRIGGER transacoes_sem_update BEFORE UPDATE ON transacoes
BEGIN SELECT RAISE(ABORT, 'transacoes e imutavel'); END;
CREATE TRIGGER transacoes_sem_delete BEFORE DELETE ON transacoes
BEGIN SELECT RAISE(ABORT, 'transacoes e imutavel'); END;

CREATE TABLE casos (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id  INTEGER NOT NULL,
    numero    INTEGER NOT NULL,
    tipo      TEXT    NOT NULL,
    alvo_id   INTEGER NOT NULL,
    mod_id    INTEGER NOT NULL,
    motivo    TEXT    NOT NULL,
    duracao_s INTEGER,
    ativo     INTEGER NOT NULL DEFAULT 1,
    criado_em INTEGER NOT NULL,
    UNIQUE (guild_id, numero)
);
CREATE INDEX idx_casos_alvo ON casos (guild_id, alvo_id, numero DESC);

CREATE TABLE tickets (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id     INTEGER NOT NULL,
    canal_id     INTEGER NOT NULL UNIQUE,
    autor_id     INTEGER NOT NULL,
    categoria    TEXT    NOT NULL,
    status       TEXT    NOT NULL DEFAULT 'aberto',
    assumido_por INTEGER,
    sla_avisado  INTEGER NOT NULL DEFAULT 0,
    criado_em    INTEGER NOT NULL,
    fechado_em   INTEGER
);
CREATE UNIQUE INDEX ux_ticket_aberto
    ON tickets (guild_id, autor_id, categoria) WHERE status = 'aberto';

-- Um pedido por proponente. O valor fica "em custódia" (já debitado) até o desfecho.
CREATE TABLE pedidos_uniao (
    guild_id      INTEGER NOT NULL,
    proponente_id INTEGER NOT NULL,
    alvo_id       INTEGER NOT NULL,
    valor         INTEGER NOT NULL,
    criado_em     INTEGER NOT NULL,
    expira_em     INTEGER NOT NULL,
    PRIMARY KEY (guild_id, proponente_id)
);

-- Apostas em andamento: se o bot reiniciar, o valor é devolvido.
CREATE TABLE jogos_pendentes (
    guild_id  INTEGER NOT NULL,
    user_id   INTEGER NOT NULL,
    jogo      TEXT    NOT NULL,
    aposta    INTEGER NOT NULL,
    criado_em INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id, jogo)
);
""",
    ),
]

MIGRACOES.append((
    2,
    """
-- Visibilidade de categoria/canal por nível (aplicada de verdade nas permissões do Discord).
CREATE TABLE visibilidade_canal (
    guild_id INTEGER NOT NULL,
    canal_id INTEGER NOT NULL,
    tier     TEXT    NOT NULL,
    PRIMARY KEY (guild_id, canal_id)
);
""",
))

MIGRACOES.append((
    3,
    """
-- Recompensas que só podem sair uma vez por chave (drop pego, pergunta do dia respondida, aniversário do ano).
-- A PRIMARY KEY garante isso mesmo com cliques simultâneos.
CREATE TABLE recompensas_unicas (
    guild_id  INTEGER NOT NULL,
    chave     TEXT    NOT NULL,
    user_id   INTEGER NOT NULL,
    valor     INTEGER NOT NULL,
    criado_em INTEGER NOT NULL,
    PRIMARY KEY (guild_id, chave)
);

-- Mensagens que já viraram pérola (para não repostar e para editar a contagem).
CREATE TABLE perolas (
    guild_id     INTEGER NOT NULL,
    msg_id       INTEGER NOT NULL,
    perola_msg_id INTEGER NOT NULL,
    criado_em    INTEGER NOT NULL,
    PRIMARY KEY (guild_id, msg_id)
);

CREATE TABLE aniversarios (
    guild_id INTEGER NOT NULL,
    user_id  INTEGER NOT NULL,
    dia      INTEGER NOT NULL,
    mes      INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id)
);
CREATE INDEX ix_aniversarios_data ON aniversarios (guild_id, mes, dia);
""",
))

MIGRACOES.append((
    4,
    """
-- Fidelidade: contadores por pessoa que contam para virar Helper (bumps, boas-vindas, denúncias, publicações).
CREATE TABLE fidelidade (
    guild_id   INTEGER NOT NULL,
    user_id    INTEGER NOT NULL,
    tipo       TEXT    NOT NULL,
    quantidade INTEGER NOT NULL DEFAULT 0 CHECK (quantidade >= 0),
    PRIMARY KEY (guild_id, user_id, tipo)
);
-- Os bumps antigos já estavam guardados como recompensas únicas 'bump:<mensagem>': entram como histórico.
INSERT INTO fidelidade (guild_id, user_id, tipo, quantidade)
    SELECT guild_id, user_id, 'bumps', COUNT(*) FROM recompensas_unicas
    WHERE chave LIKE 'bump:%' GROUP BY guild_id, user_id;

-- Quem entrou há pouco (para contar boas-vindas). Linhas velhas são limpas a cada entrada nova.
CREATE TABLE entradas_recentes (
    guild_id  INTEGER NOT NULL,
    user_id   INTEGER NOT NULL,
    entrou_em INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id)
);

-- Uma boa-vinda por par (quem saudou, novato). entrada_em liga à entrada para desfazer se o novato sair logo.
CREATE TABLE boas_vindas_dadas (
    guild_id   INTEGER NOT NULL,
    membro_id  INTEGER NOT NULL,
    novato_id  INTEGER NOT NULL,
    entrada_em INTEGER NOT NULL,
    criado_em  INTEGER NOT NULL,
    PRIMARY KEY (guild_id, membro_id, novato_id)
);
CREATE INDEX ix_boas_vindas_novato ON boas_vindas_dadas (guild_id, novato_id);

-- Publicações contadas (limites por tempo, desconto se apagar logo e histórico para a staff conferir).
CREATE TABLE publicacoes (
    guild_id  INTEGER NOT NULL,
    msg_id    INTEGER NOT NULL,
    canal_id  INTEGER NOT NULL,
    user_id   INTEGER NOT NULL,
    criado_em INTEGER NOT NULL,
    PRIMARY KEY (guild_id, msg_id)
);
CREATE INDEX ix_publicacoes_user ON publicacoes (guild_id, user_id, criado_em);

-- Decisão da staff no tíquete: denúncia ('aprovada' | 'rejeitada') ou pedido de rank ('promovido' | 'recusado').
-- Só a primeira vale.
ALTER TABLE tickets ADD COLUMN avaliacao TEXT;
ALTER TABLE tickets ADD COLUMN avaliado_por INTEGER;
""",
))

MIGRACOES.append((
    5,
    """
-- Cérebro da Kiza: fatos duradouros que ela lembra sobre cada pessoa (curtos, ditos pela própria pessoa).
CREATE TABLE cerebro_memorias (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id  INTEGER NOT NULL,
    user_id   INTEGER NOT NULL,
    fato      TEXT    NOT NULL,
    criado_em INTEGER NOT NULL
);
CREATE INDEX ix_cerebro_memorias_user ON cerebro_memorias (guild_id, user_id, id);
""",
))

MIGRACOES.append((
    6,
    """
-- Figurinhas: inventário por pessoa e o controle do pacotinho grátis do dia.
CREATE TABLE figurinhas (
    guild_id    INTEGER NOT NULL,
    user_id     INTEGER NOT NULL,
    carta_id    TEXT    NOT NULL,
    quantidade  INTEGER NOT NULL CHECK (quantidade > 0),
    primeira_em INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id, carta_id)
);
CREATE TABLE figurinhas_gratis (
    guild_id INTEGER NOT NULL,
    user_id  INTEGER NOT NULL,
    dia      TEXT    NOT NULL,
    PRIMARY KEY (guild_id, user_id)
);
""",
))

# Ponte com o Minecraft: vínculo Discord <-> jogador, códigos de vínculo, livro de sincronização (idempotente) e fila do chat.
MIGRACOES.append((
    7,
    """
-- Um vínculo por pessoa e por conta do jogo. mc_id é o id do jogador no mundo (pode mudar se o mundo mudar: então a conta é
-- reconhecida pelo nome e o id é atualizado); mc_nome_norm é o nome sem caixa nem espaços repetidos.
CREATE TABLE mc_vinculos (
    guild_id     INTEGER NOT NULL,
    user_id      INTEGER NOT NULL,
    mc_id        TEXT    NOT NULL,
    mc_nome      TEXT    NOT NULL,
    mc_nome_norm TEXT    NOT NULL,
    vinculado_em INTEGER NOT NULL,
    visto_em     INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id)
);
CREATE UNIQUE INDEX ux_mc_vinculo_nome ON mc_vinculos (guild_id, mc_nome_norm);
CREATE UNIQUE INDEX ux_mc_vinculo_id   ON mc_vinculos (guild_id, mc_id);

-- Códigos que o jogo mostra na tela preta; a pessoa digita /minecraft vincular no Discord. Um código vivo por jogador.
CREATE TABLE mc_codigos (
    guild_id     INTEGER NOT NULL,
    codigo       TEXT    NOT NULL,
    mc_id        TEXT    NOT NULL,
    mc_nome      TEXT    NOT NULL,
    mc_nome_norm TEXT    NOT NULL,
    criado_em    INTEGER NOT NULL,
    expira_em    INTEGER NOT NULL,
    PRIMARY KEY (guild_id, codigo)
);
CREATE UNIQUE INDEX ux_mc_codigo_id ON mc_codigos (guild_id, mc_id);

-- O jogo manda a diferença de Caudas e XP desde a última sincronização, com uma chave única por envio: reenviar a mesma
-- chave (resposta perdida) não soma duas vezes. O saldo e o XP do Discord são a verdade; o jogo copia de volta.
CREATE TABLE mc_sync (
    guild_id   INTEGER NOT NULL,
    mc_id      TEXT    NOT NULL,
    chave      TEXT    NOT NULL,
    user_id    INTEGER NOT NULL,
    d_caudas   INTEGER NOT NULL,
    d_xp       INTEGER NOT NULL,
    saldo_apos INTEGER NOT NULL,
    xp_apos    INTEGER NOT NULL,
    criado_em  INTEGER NOT NULL,
    PRIMARY KEY (guild_id, mc_id, chave)
);

-- Mensagens do canal da ponte esperando o jogo buscar (o jogo guarda até onde leu).
CREATE TABLE mc_chat (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id  INTEGER NOT NULL,
    nome      TEXT    NOT NULL,
    texto     TEXT    NOT NULL,
    criado_em INTEGER NOT NULL
);

-- Quem vinculou, trocou ou desvinculou (para a staff conferir; nunca é apagado).
CREATE TABLE mc_historico (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id  INTEGER NOT NULL,
    user_id   INTEGER NOT NULL,
    mc_id     TEXT,
    mc_nome   TEXT,
    evento    TEXT    NOT NULL,
    criado_em INTEGER NOT NULL
);
""",
))


# Kitsune controlado pelo jogo: o que o servidor de Minecraft diz sobre o selo de cada pessoa (o cargo do Discord só espelha isto).
MIGRACOES.append((
    8,
    """
-- ativo: tem o selo no jogo agora; ate: fim do prazo em ms (0 = sem prazo). O cargo do Discord segue (ativo e ainda no prazo).
CREATE TABLE mc_kitsune (
    guild_id      INTEGER NOT NULL,
    user_id       INTEGER NOT NULL,
    ativo         INTEGER NOT NULL CHECK (ativo IN (0, 1)),
    ate           INTEGER NOT NULL DEFAULT 0,
    atualizado_em INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id)
);
""",
))


# Apoio ao servidor: pagamentos por PIX (compra de Kitsune e doações) e as metas de arrecadação. Valores sempre em centavos.
MIGRACOES.append((
    9,
    """
CREATE TABLE metas (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id       INTEGER NOT NULL,
    titulo         TEXT    NOT NULL,
    descricao      TEXT    NOT NULL DEFAULT '',
    alvo_centavos  INTEGER NOT NULL CHECK (alvo_centavos > 0),
    criada_em      INTEGER NOT NULL,
    prazo          INTEGER NOT NULL DEFAULT 0,      -- ts em segundos; 0 = sem prazo
    encerrada_em   INTEGER NOT NULL DEFAULT 0,      -- 0 = ativa
    motivo_fim     TEXT    NOT NULL DEFAULT ''      -- concluida, prazo ou encerrada
);
CREATE INDEX ix_metas_ativas ON metas (guild_id, encerrada_em);

CREATE TABLE pagamentos (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id        INTEGER NOT NULL,
    user_id         INTEGER NOT NULL,
    tipo            TEXT    NOT NULL CHECK (tipo IN ('kitsune', 'doacao')),
    valor_centavos  INTEGER NOT NULL CHECK (valor_centavos > 0),
    meses           INTEGER NOT NULL DEFAULT 0,
    meta_id         INTEGER,                         -- doação: a meta que recebeu (NULL = geral)
    anonimo         INTEGER NOT NULL DEFAULT 0,
    mensagem        TEXT    NOT NULL DEFAULT '',
    status          TEXT    NOT NULL DEFAULT 'pendente' CHECK (status IN ('pendente', 'pago', 'expirado', 'cancelado')),
    ref             TEXT    NOT NULL UNIQUE,         -- a nossa referência, enviada ao provedor
    provedor_id     TEXT    UNIQUE,                  -- o id do pagamento no provedor (Mercado Pago)
    copia_cola      TEXT    NOT NULL DEFAULT '',
    qr_base64       TEXT    NOT NULL DEFAULT '',
    criado_em       INTEGER NOT NULL,
    expira_em       INTEGER NOT NULL,
    pago_em         INTEGER NOT NULL DEFAULT 0,
    kitsune_ate     INTEGER NOT NULL DEFAULT 0,      -- ms: fim do prazo que esta compra dá (já somado às anteriores)
    aplicado        INTEGER NOT NULL DEFAULT 0,      -- o Discord já recebeu o efeito (cargo, aviso, mural)
    jogo_ok         INTEGER NOT NULL DEFAULT 0       -- o jogo já confirmou o selo (só compra de Kitsune)
);
CREATE INDEX ix_pagamentos_status ON pagamentos (status, expira_em);
CREATE INDEX ix_pagamentos_pessoa ON pagamentos (guild_id, user_id);
""",
))


# Metas com imagem e cor própria (a imagem fica no banco, porque o link de anexo do Discord expira).
MIGRACOES.append((
    10,
    """
ALTER TABLE metas ADD COLUMN imagem BLOB;
ALTER TABLE metas ADD COLUMN imagem_tipo TEXT NOT NULL DEFAULT '';
ALTER TABLE metas ADD COLUMN cor INTEGER NOT NULL DEFAULT 0;
""",
))


# Caixinhas: contabilidade do que entrou (pagamentos) e do que saiu (gastos que a staff registra) em cada "caixinha".
# O dinheiro de verdade fica na conta do Mercado Pago; isto só organiza a conta para o dono saber quanto é de quê.
MIGRACOES.append((
    11,
    """
CREATE TABLE gastos (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id        INTEGER NOT NULL,
    user_id         INTEGER NOT NULL,                 -- quem registrou
    caixinha        TEXT    NOT NULL,                 -- kitsune, geral ou meta:<id>
    valor_centavos  INTEGER NOT NULL CHECK (valor_centavos > 0),
    motivo          TEXT    NOT NULL,
    criado_em       INTEGER NOT NULL
);
CREATE INDEX ix_gastos_guild ON gastos (guild_id, caixinha);
""",
))


# Convide um amigo: link pessoal de cada pessoa e quem entrou por cada link (uma vez só por pessoa).
MIGRACOES.append((
    12,
    """
CREATE TABLE convites (
    guild_id   INTEGER NOT NULL,
    user_id    INTEGER NOT NULL,
    codigo     TEXT    NOT NULL,
    criado_em  INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id)
);
CREATE UNIQUE INDEX ux_convites_codigo ON convites (guild_id, codigo);
CREATE TABLE convidados (
    guild_id       INTEGER NOT NULL,
    convidado_id   INTEGER NOT NULL,
    convidante_id  INTEGER NOT NULL,
    codigo         TEXT    NOT NULL,
    entrou_em      INTEGER NOT NULL,
    status         TEXT    NOT NULL DEFAULT 'pendente',   -- pendente, pago, teto, saiu, expirado, recusado
    fechado_em     INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, convidado_id)
);
CREATE INDEX ux_convidados ON convidados (guild_id, convidante_id, status);
""",
))


# Placares: tempo em call (qualquer sala) e tempo de jogo no Minecraft (por nome do jogador, com ou sem conta ligada).
MIGRACOES.append((
    13,
    """
CREATE TABLE voz_tempo (
    guild_id  INTEGER NOT NULL,
    user_id   INTEGER NOT NULL,
    minutos   INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, user_id)
);
CREATE TABLE mc_tempo (
    guild_id   INTEGER NOT NULL,
    nome_norm  TEXT    NOT NULL,
    nome       TEXT    NOT NULL,
    total_s    INTEGER NOT NULL DEFAULT 0,
    sessao_s   INTEGER NOT NULL DEFAULT 0,   -- sessão em andamento (ou a última)
    maior_s    INTEGER NOT NULL DEFAULT 0,   -- maior sessão seguida de todas
    visto_em   INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, nome_norm)
);
""",
))


# Votações leves dos Kitsunes (só quem tem o selo vota; um voto por pessoa, que pode mudar até o fim).
MIGRACOES.append((
    14,
    """
CREATE TABLE votacoes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id    INTEGER NOT NULL,
    canal_id    INTEGER NOT NULL,
    mensagem_id INTEGER NOT NULL DEFAULT 0,
    titulo      TEXT    NOT NULL,
    opcoes      TEXT    NOT NULL,          -- JSON: lista de textos
    criada_por  INTEGER NOT NULL,
    criada_em   INTEGER NOT NULL,
    encerra_em  INTEGER NOT NULL,
    encerrada   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_votacoes_abertas ON votacoes (encerrada, encerra_em);
CREATE TABLE votos (
    votacao_id INTEGER NOT NULL,
    user_id    INTEGER NOT NULL,
    opcao      INTEGER NOT NULL,
    PRIMARY KEY (votacao_id, user_id)
);
""",
))

MIGRACOES.append((
    15,
    """
ALTER TABLE perfis ADD COLUMN ativo_em INTEGER NOT NULL DEFAULT 0;
CREATE INDEX idx_perfis_ativo ON perfis (guild_id, ativo_em);
""",
))


# Evento de Halloween "O Último Outono de Hollow": quem concluiu e em que ordem (uma linha por jogador).
MIGRACOES.append((
    16,
    """
CREATE TABLE hollow_conclusoes (
    guild_id  INTEGER NOT NULL,
    nome_norm TEXT    NOT NULL,
    nome      TEXT    NOT NULL,
    posicao   INTEGER NOT NULL,
    quando    INTEGER NOT NULL,
    user_id   INTEGER,
    PRIMARY KEY (guild_id, nome_norm)
);
""",
))


# Feedback do servidor + códigos de resgate de Caudas (o do feedback é pessoal: só o dono do código resgata).
MIGRACOES.append((
    17,
    """
CREATE TABLE feedbacks (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id  INTEGER NOT NULL,
    user_id   INTEGER NOT NULL,
    nota      INTEGER NOT NULL,
    texto     TEXT    NOT NULL,
    melhorar  TEXT    NOT NULL DEFAULT '',
    codigo    TEXT,
    criado_em INTEGER NOT NULL
);
CREATE INDEX ix_feedbacks_usuario ON feedbacks (guild_id, user_id, criado_em);
CREATE TABLE codigos (
    codigo    TEXT    PRIMARY KEY,
    guild_id  INTEGER NOT NULL,
    caudas    INTEGER NOT NULL,
    usos_max  INTEGER NOT NULL DEFAULT 1,      -- 0 = ilimitado
    usos      INTEGER NOT NULL DEFAULT 0,
    expira_em INTEGER NOT NULL DEFAULT 0,      -- 0 = nunca
    ativo     INTEGER NOT NULL DEFAULT 1,
    criado_por INTEGER NOT NULL DEFAULT 0,     -- 0 = a própria Kiza
    criado_em INTEGER NOT NULL,
    motivo    TEXT    NOT NULL DEFAULT '',
    dono_id   INTEGER NOT NULL DEFAULT 0       -- 0 = qualquer um; senão só essa pessoa resgata
);
CREATE TABLE codigos_usos (
    codigo  TEXT    NOT NULL,
    user_id INTEGER NOT NULL,
    mc_nome TEXT    NOT NULL,
    quando  INTEGER NOT NULL,
    PRIMARY KEY (codigo, user_id)
);
CREATE TABLE codigos_tentativas (
    user_id INTEGER NOT NULL,
    quando  INTEGER NOT NULL
);
CREATE INDEX ix_codigos_tentativas ON codigos_tentativas (user_id, quando);
""",
))


# Feedback: o código passa a ser entregue pela staff depois da avaliação no DISBOARD (quando e por quem).
MIGRACOES.append((
    18,
    """
ALTER TABLE feedbacks ADD COLUMN codigo_entregue_em INTEGER NOT NULL DEFAULT 0;
ALTER TABLE feedbacks ADD COLUMN entregue_por INTEGER NOT NULL DEFAULT 0;
ALTER TABLE feedbacks ADD COLUMN recusado_em INTEGER NOT NULL DEFAULT 0;
""",
))


# Apelido do Discord sincronizado com o jogo ([TAG] Apelido): o que o jogo mandou por último, o que o bot aplicou e o apelido
# original da pessoa (para restaurar). ligado = 0 é o opt-out dela; suspenso_ate (epoch s) para depois de um erro de permissão.
MIGRACOES.append((
    19,
    """
CREATE TABLE nick_sinc (
    guild_id     INTEGER NOT NULL,
    user_id      INTEGER NOT NULL,
    ligado       INTEGER NOT NULL DEFAULT 1 CHECK (ligado IN (0, 1)),
    cla          TEXT    NOT NULL DEFAULT '',
    apelido      TEXT    NOT NULL DEFAULT '',
    guardou      INTEGER NOT NULL DEFAULT 0 CHECK (guardou IN (0, 1)),  -- 1 = `original` vale (pode ser NULL: sem apelido antes)
    original     TEXT,
    aplicado     TEXT    NOT NULL DEFAULT '',
    suspenso_ate INTEGER NOT NULL DEFAULT 0,
    atualizado_em INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, user_id)
);
""",
))


# Atividade da equipe no jogo (modo Staff): cada entrada, saída e teleporte, para o /equipe mostrar o que cada pessoa fez na semana.
# O nome do jogador é a chave (o jogo manda só o nome); alvo e duracao_s só valem em "tp" e "saiu".
MIGRACOES.append((
    20,
    """
CREATE TABLE adm_atividade (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id    INTEGER NOT NULL,
    mc_nome     TEXT    NOT NULL,
    mc_nome_norm TEXT   NOT NULL,
    acao        TEXT    NOT NULL CHECK (acao IN ('entrou', 'saiu', 'tp')),
    alvo        TEXT    NOT NULL DEFAULT '',
    duracao_s   INTEGER NOT NULL DEFAULT 0,
    criado_em   INTEGER NOT NULL
);
CREATE INDEX idx_adm_atividade ON adm_atividade (guild_id, criado_em);
""",
))


# Incidentes: denúncias dos jogadores (in-game), alertas automáticos (anti-dupe, anti-xray) e investigações da equipe, no mesmo modelo.
# Um incidente é informação para investigar, não prova. `descricao` é o que o denunciante escreveu; `dados` é o que o SERVIDOR coletou (JSON).
# `grupo` agrupa alertas repetidos do mesmo caso (um incidente aberto por grupo). Nada aqui pune sozinho.
MIGRACOES.append((
    21,
    """
CREATE TABLE incidentes (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id         INTEGER NOT NULL,
    origem           TEXT    NOT NULL CHECK (origem IN ('denuncia', 'antidupe', 'antixray', 'manual')),
    categoria        TEXT    NOT NULL,
    estado           TEXT    NOT NULL DEFAULT 'pendente'
                     CHECK (estado IN ('pendente', 'em_analise', 'evidencia_insuficiente', 'confirmada', 'nao_confirmada', 'encerrada')),
    confianca        TEXT    NOT NULL DEFAULT '' CHECK (confianca IN ('', 'indicio', 'padrao', 'confirmada')),
    denunciante_id   TEXT    NOT NULL DEFAULT '',
    denunciante_nome TEXT    NOT NULL DEFAULT '',
    alvo_id          TEXT    NOT NULL DEFAULT '',
    alvo_nome        TEXT    NOT NULL DEFAULT '',
    alvo_norm        TEXT    NOT NULL DEFAULT '',
    descricao        TEXT    NOT NULL DEFAULT '',
    dados            TEXT    NOT NULL DEFAULT '{}',
    grupo            TEXT    NOT NULL DEFAULT '',
    responsavel_id   INTEGER NOT NULL DEFAULT 0,
    duplicado_de     INTEGER NOT NULL DEFAULT 0,
    canal_id         INTEGER NOT NULL DEFAULT 0,
    mensagem_id      INTEGER NOT NULL DEFAULT 0,
    avisado          INTEGER NOT NULL DEFAULT 0 CHECK (avisado IN (0, 1)),
    criado_em        INTEGER NOT NULL,
    atualizado_em    INTEGER NOT NULL
);
CREATE INDEX idx_inc_estado  ON incidentes (guild_id, estado, criado_em);
CREATE INDEX idx_inc_alvo    ON incidentes (guild_id, alvo_norm, criado_em);
CREATE INDEX idx_inc_autor   ON incidentes (guild_id, denunciante_id, criado_em);
CREATE INDEX idx_inc_grupo   ON incidentes (guild_id, grupo);

CREATE TABLE incidente_historico (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    incidente_id INTEGER NOT NULL REFERENCES incidentes (id) ON DELETE CASCADE,
    quando       INTEGER NOT NULL,
    ator         TEXT    NOT NULL,
    acao         TEXT    NOT NULL,
    de           TEXT    NOT NULL DEFAULT '',
    para         TEXT    NOT NULL DEFAULT '',
    nota         TEXT    NOT NULL DEFAULT ''
);
CREATE INDEX idx_inc_hist ON incidente_historico (incidente_id, quando);

CREATE TABLE incidente_evidencias (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    incidente_id INTEGER NOT NULL REFERENCES incidentes (id) ON DELETE CASCADE,
    quando       INTEGER NOT NULL,
    fonte        TEXT    NOT NULL CHECK (fonte IN ('denunciante', 'servidor', 'equipe')),
    tipo         TEXT    NOT NULL,
    conteudo     TEXT    NOT NULL
);
CREATE INDEX idx_inc_evid ON incidente_evidencias (incidente_id, quando);

CREATE TABLE incidente_relacoes (
    a    INTEGER NOT NULL REFERENCES incidentes (id) ON DELETE CASCADE,
    b    INTEGER NOT NULL REFERENCES incidentes (id) ON DELETE CASCADE,
    tipo TEXT    NOT NULL DEFAULT 'relacionada' CHECK (tipo IN ('relacionada', 'duplicada')),
    PRIMARY KEY (a, b)
);

CREATE TABLE incidente_abusos (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id   INTEGER NOT NULL,
    jogador_id TEXT    NOT NULL,
    nome       TEXT    NOT NULL DEFAULT '',
    motivo     TEXT    NOT NULL,
    criado_em  INTEGER NOT NULL
);
CREATE INDEX idx_inc_abuso ON incidente_abusos (guild_id, jogador_id, criado_em);
""",
))


# Histórico seletivo de blocos (baús, hoppers, pistões, TNT, minérios raros, placas...): quem fez o quê, onde e quando. Autoria vazia = desconhecida
# (pistão, hopper e TNT não dizem quem os usou). Retenção configurável (ajuste blocos_retencao_dias): o bot apaga os registros velhos.
MIGRACOES.append((
    22,
    """
CREATE TABLE acoes_bloco (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id     INTEGER NOT NULL,
    ts           INTEGER NOT NULL,
    jogador_id   TEXT    NOT NULL DEFAULT '',
    jogador_nome TEXT    NOT NULL DEFAULT '',
    acao         TEXT    NOT NULL,
    bloco        TEXT    NOT NULL,
    dim          TEXT    NOT NULL,
    x            INTEGER NOT NULL,
    y            INTEGER NOT NULL,
    z            INTEGER NOT NULL,
    extra        TEXT    NOT NULL DEFAULT ''
);
CREATE INDEX idx_blocos_jogador ON acoes_bloco (guild_id, jogador_id, ts);
CREATE INDEX idx_blocos_area    ON acoes_bloco (guild_id, dim, x, z, ts);
CREATE INDEX idx_blocos_ts      ON acoes_bloco (ts);
""",
))


# Central de Divulgação: envio de vídeos, aprovação, campanhas de 30 dias, métricas, recompensas e auditoria. Nada aqui se apaga: campanhas
# expiradas, recusadas ou premiadas ficam para sempre. A meta e a recompensa de cada campanha são COPIADAS na hora do registro (snapshot),
# então mudar a tabela de recompensas depois não prejudica ninguém.
MIGRACOES.append((
    23,
    """
CREATE TABLE div_recompensas (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id   INTEGER NOT NULL,
    nome       TEXT    NOT NULL,
    meta_views INTEGER NOT NULL DEFAULT 0 CHECK (meta_views >= 0),      -- 0 = vale ao publicar (depois da aprovação do dono)
    tipo       TEXT    NOT NULL DEFAULT 'kitsune_dias' CHECK (tipo IN ('kitsune_dias')),
    valor      INTEGER NOT NULL CHECK (valor > 0),
    ativa      INTEGER NOT NULL DEFAULT 1,
    criada_em  INTEGER NOT NULL
);
CREATE INDEX ix_div_rec ON div_recompensas (guild_id, ativa, meta_views);

CREATE TABLE div_submissoes (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id           INTEGER NOT NULL,
    user_id            INTEGER NOT NULL,
    user_tag           TEXT    NOT NULL DEFAULT '',
    plataforma         TEXT    NOT NULL CHECK (plataforma IN ('tiktok', 'instagram', 'youtube')),
    usuario_plataforma TEXT    NOT NULL DEFAULT '',
    autoria            TEXT    NOT NULL CHECK (autoria IN ('propria', 'autorizada')),
    legenda            TEXT    NOT NULL DEFAULT '',
    hashtags           TEXT    NOT NULL DEFAULT '',
    musica             TEXT    NOT NULL DEFAULT '',
    criador            TEXT    NOT NULL DEFAULT '',
    observacoes        TEXT    NOT NULL DEFAULT '',
    meta_desejada      INTEGER NOT NULL DEFAULT 0,
    arquivo_nome       TEXT    NOT NULL DEFAULT '',
    arquivo_tamanho    INTEGER NOT NULL DEFAULT 0,
    arquivo_link       TEXT    NOT NULL DEFAULT '',
    capa_nome          TEXT    NOT NULL DEFAULT '',
    estado             TEXT    NOT NULL DEFAULT 'rascunho'
        CHECK (estado IN ('rascunho', 'aguardando_analise', 'alteracoes_solicitadas', 'aprovada', 'recusada', 'publicada')),
    motivo             TEXT    NOT NULL DEFAULT '',
    revisoes           INTEGER NOT NULL DEFAULT 0,
    decidido_por       INTEGER NOT NULL DEFAULT 0,
    decidido_em        INTEGER NOT NULL DEFAULT 0,
    admin_canal_id     INTEGER NOT NULL DEFAULT 0,                      -- onde está a mensagem com o arquivo (canal da equipe ou DM)
    admin_msg_id       INTEGER NOT NULL DEFAULT 0,
    criada_em          INTEGER NOT NULL,
    enviada_em         INTEGER NOT NULL DEFAULT 0,
    atualizada_em      INTEGER NOT NULL
);
CREATE INDEX ix_div_sub_user   ON div_submissoes (guild_id, user_id, estado);
CREATE INDEX ix_div_sub_estado ON div_submissoes (guild_id, estado, enviada_em);

CREATE TABLE div_campanhas (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id            INTEGER NOT NULL,
    user_id             INTEGER NOT NULL,
    submissao_id        INTEGER NOT NULL UNIQUE REFERENCES div_submissoes (id),
    plataforma          TEXT    NOT NULL,
    url                 TEXT    NOT NULL,
    video_id            TEXT    NOT NULL DEFAULT '',
    publicado_em        INTEGER NOT NULL,
    inicio              INTEGER NOT NULL,                               -- o prazo conta a partir do registro da publicação
    fim                 INTEGER NOT NULL,
    meta_views          INTEGER NOT NULL DEFAULT 0,
    recompensa_id       INTEGER NOT NULL DEFAULT 0,
    recompensa_nome     TEXT    NOT NULL DEFAULT '',
    recompensa_tipo     TEXT    NOT NULL DEFAULT '',
    recompensa_valor    INTEGER NOT NULL DEFAULT 0,
    estado              TEXT    NOT NULL DEFAULT 'em_andamento'
        CHECK (estado IN ('em_andamento', 'meta_atingida', 'aguardando_recompensa', 'premiada', 'expirada', 'suspensa')),
    estado_recompensa   TEXT    NOT NULL DEFAULT 'prevista'
        CHECK (estado_recompensa IN ('nenhuma', 'prevista', 'aguardando_aprovacao', 'aprovada', 'entregue', 'recusada')),
    views_atuais        INTEGER NOT NULL DEFAULT 0,
    views_max           INTEGER NOT NULL DEFAULT 0,
    metrica_em          INTEGER NOT NULL DEFAULT 0,                     -- última métrica que deu certo
    metrica_origem      TEXT    NOT NULL DEFAULT '',                    -- 'api' ou 'manual'
    ultima_verificacao  INTEGER NOT NULL DEFAULT 0,                     -- última tentativa (deu certo ou não)
    meta_atingida_em    INTEGER NOT NULL DEFAULT 0,
    notificado_meta     INTEGER NOT NULL DEFAULT 0,
    aviso_fim           INTEGER NOT NULL DEFAULT 0,
    observacoes         TEXT    NOT NULL DEFAULT '',
    registrado_por      INTEGER NOT NULL,
    criada_em           INTEGER NOT NULL
);
CREATE INDEX ix_div_camp_user   ON div_campanhas (guild_id, user_id);
CREATE INDEX ix_div_camp_estado ON div_campanhas (estado, fim);

CREATE TABLE div_metricas (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    campanha_id    INTEGER NOT NULL REFERENCES div_campanhas (id),
    views          INTEGER NOT NULL CHECK (views >= 0),
    origem         TEXT    NOT NULL CHECK (origem IN ('api', 'manual')),
    fonte          TEXT    NOT NULL DEFAULT '',                         -- manual: de onde veio a evidência
    responsavel_id INTEGER NOT NULL DEFAULT 0,
    criada_em      INTEGER NOT NULL
);
CREATE INDEX ix_div_met ON div_metricas (campanha_id, criada_em);

CREATE TABLE div_concessoes (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    campanha_id  INTEGER NOT NULL UNIQUE REFERENCES div_campanhas (id),  -- uma recompensa por campanha, garantido pelo banco
    guild_id     INTEGER NOT NULL,
    user_id      INTEGER NOT NULL,
    tipo         TEXT    NOT NULL,
    valor        INTEGER NOT NULL,
    kitsune_ate  INTEGER NOT NULL DEFAULT 0,                             -- ms: fim do prazo (já somado ao que a pessoa tinha)
    aprovado_por INTEGER NOT NULL,
    aprovado_em  INTEGER NOT NULL,
    aplicado     INTEGER NOT NULL DEFAULT 0,                             -- o Discord já recebeu (cargo, aviso)
    jogo_ok      INTEGER NOT NULL DEFAULT 0,                             -- o jogo já confirmou o selo
    observacao   TEXT    NOT NULL DEFAULT ''
);
CREATE INDEX ix_div_conc_user ON div_concessoes (guild_id, user_id);

CREATE TABLE div_auditoria (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id  INTEGER NOT NULL,
    ts        INTEGER NOT NULL,
    ator_id   INTEGER NOT NULL DEFAULT 0,                                -- 0 = a própria Kiza (rotina automática)
    acao      TEXT    NOT NULL,
    alvo_tipo TEXT    NOT NULL DEFAULT '',
    alvo_id   INTEGER NOT NULL DEFAULT 0,
    detalhe   TEXT    NOT NULL DEFAULT ''
);
CREATE INDEX ix_div_aud ON div_auditoria (guild_id, ts);
CREATE INDEX ix_div_aud_alvo ON div_auditoria (alvo_tipo, alvo_id);
""",
))

# Bônus de pings no /daily: uma linha por pessoa, origem ('dc' = /daily do Discord, 'mc' = diária do jogo) e dia. A chave primária
# garante que o bônus é pago UMA vez (reenvio do jogo ou clique duplo não pagam de novo) e guarda o que foi pago, para conferência.
MIGRACOES.append((
    24,
    """
CREATE TABLE ping_bonus (
    guild_id  INTEGER NOT NULL,
    user_id   INTEGER NOT NULL,
    origem    TEXT    NOT NULL CHECK (origem IN ('dc', 'mc')),
    dia       TEXT    NOT NULL,                       -- AAAA-MM-DD (Brasília)
    pings     INTEGER NOT NULL CHECK (pings > 0),
    caudas    INTEGER NOT NULL DEFAULT 0,
    xp        INTEGER NOT NULL DEFAULT 0,
    criado_em INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id, origem, dia)
);
CREATE INDEX ix_ping_bonus_user ON ping_bonus (guild_id, user_id);
""",
))

# Saudade: quem passa dias sem falar no Discord nem jogar recebe DMs da Kiza (10, 20 e 30 dias). Uma linha por pessoa: a última fala no
# Discord, o último passo já enviado, quando foi e se pediu para parar.
MIGRACOES.append((
    25,
    """
CREATE TABLE saudade (
    guild_id   INTEGER NOT NULL,
    user_id    INTEGER NOT NULL,
    msg_em     INTEGER NOT NULL,                 -- última mensagem no servidor (ou o dia em que a Kiza passou a contar)
    estagio    INTEGER NOT NULL DEFAULT 0,       -- 0 nenhum, 1 (10 dias), 2 (20 dias), 3 (30 dias, despedida)
    enviado_em INTEGER NOT NULL DEFAULT 0,
    optout     INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, user_id)
);
""",
))

# Kitsune perdido: quem é BANIDO COM PROVAS por quebrar as regras perde o Kitsune sem direito a revogação nem devolução do pagamento.
# Uma linha por pessoa (permanente). `liberado_em` só é preenchido pela staff (Admin/Dono), em caso excepcional, e fica registrado.
MIGRACOES.append((
    26,
    """
ALTER TABLE casos ADD COLUMN prova TEXT;

CREATE TABLE kitsune_perdido (
    guild_id     INTEGER NOT NULL,
    user_id      INTEGER NOT NULL,
    caso_numero  INTEGER NOT NULL,
    aplicado_por INTEGER NOT NULL,
    motivo       TEXT    NOT NULL,
    prova        TEXT    NOT NULL,
    criado_em    INTEGER NOT NULL,
    liberado_em  INTEGER,
    liberado_por INTEGER,
    liberado_motivo TEXT,
    PRIMARY KEY (guild_id, user_id)
);
""",
))

# Banimento unificado Discord <-> Minecraft: UMA lista (o bot é a fonte da verdade). No jogo o ban é um kick repetido: o addon recebe esta lista
# e expulsa quem estiver nela toda vez que entra. Vale sem vínculo (só pelo nick do jogo, ou só pelo Discord). `origem` diz de onde veio o ban
# (para nunca reenviar ao lado de onde ele nasceu).
MIGRACOES.append((
    27,
    """
CREATE TABLE banimentos (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id         INTEGER NOT NULL,
    mc_id            TEXT    NOT NULL DEFAULT '',
    mc_nome          TEXT    NOT NULL DEFAULT '',
    mc_nome_norm     TEXT    NOT NULL DEFAULT '',
    user_id          INTEGER NOT NULL DEFAULT 0,
    motivo           TEXT    NOT NULL,
    prova            TEXT    NOT NULL DEFAULT '',
    caso_numero      INTEGER NOT NULL DEFAULT 0,
    origem           TEXT    NOT NULL CHECK (origem IN ('discord', 'jogo')),
    aplicado_por     TEXT    NOT NULL DEFAULT '',
    criado_em        INTEGER NOT NULL,
    ativo            INTEGER NOT NULL DEFAULT 1,
    desbanido_em     INTEGER,
    desbanido_por    TEXT,
    desbanido_motivo TEXT,
    desbanido_origem TEXT
);
CREATE INDEX ix_banimentos_ativos ON banimentos (guild_id, ativo);
CREATE INDEX ix_banimentos_user ON banimentos (guild_id, user_id);
CREATE INDEX ix_banimentos_nome ON banimentos (guild_id, mc_nome_norm);
""",
))


# Canal Discord dos clãs (nível 7+): um clã do jogo (id estável) = uma categoria + 2 cargos no Discord. UNIQUE(guild, cla_id) é o que garante
# que clicar duas vezes (ou o evento chegar repetido) nunca cria recursos duplicados. Ids 0 = recurso ainda não criado ou apagado à mão.
# Auditoria administrativa: só se acrescenta. Os gatilhos recusam UPDATE e DELETE: erro se corrige com um evento novo, nunca editando o antigo.
MIGRACOES.append((
    28,
    """
CREATE TABLE cla_discord (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id      INTEGER NOT NULL,
    cla_id        TEXT    NOT NULL,
    cla_tag       TEXT    NOT NULL,
    cla_nome      TEXT    NOT NULL,
    categoria_id  INTEGER NOT NULL DEFAULT 0,
    cargo_lider   INTEGER NOT NULL DEFAULT 0,
    cargo_membro  INTEGER NOT NULL DEFAULT 0,
    canais        TEXT    NOT NULL DEFAULT '{}',
    estado        TEXT    NOT NULL DEFAULT 'ativo' CHECK (estado IN ('ativo', 'arquivado')),
    hash_sync     TEXT    NOT NULL DEFAULT '',
    criado_por    TEXT    NOT NULL DEFAULT '',
    criado_em     INTEGER NOT NULL,
    atualizado_em INTEGER NOT NULL,
    UNIQUE (guild_id, cla_id)
);

CREATE TABLE auditoria (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id   INTEGER NOT NULL,
    ts         INTEGER NOT NULL,
    ator_tipo  TEXT    NOT NULL CHECK (ator_tipo IN ('discord', 'jogo', 'sistema')),
    ator_id    TEXT    NOT NULL DEFAULT '',
    ator_nome  TEXT    NOT NULL DEFAULT '',
    acao       TEXT    NOT NULL,
    alvo_tipo  TEXT    NOT NULL DEFAULT '',
    alvo_id    TEXT    NOT NULL DEFAULT '',
    alvo_nome  TEXT    NOT NULL DEFAULT '',
    antes      TEXT    NOT NULL DEFAULT '',
    depois     TEXT    NOT NULL DEFAULT '',
    motivo     TEXT    NOT NULL DEFAULT '',
    resultado  TEXT    NOT NULL DEFAULT 'ok' CHECK (resultado IN ('ok', 'falha', 'negado'))
);
CREATE INDEX ix_auditoria_ts   ON auditoria (guild_id, ts);
CREATE INDEX ix_auditoria_alvo ON auditoria (guild_id, alvo_tipo, alvo_id, ts);
CREATE INDEX ix_auditoria_ator ON auditoria (guild_id, ator_id, ts);
CREATE TRIGGER auditoria_sem_update BEFORE UPDATE ON auditoria BEGIN SELECT RAISE(ABORT, 'auditoria e imutavel: registre um evento novo'); END;
CREATE TRIGGER auditoria_sem_delete BEFORE DELETE ON auditoria BEGIN SELECT RAISE(ABORT, 'auditoria e imutavel: registre um evento novo'); END;
""",
))


# Exílio: banimento SÓ do Minecraft (kick repetido), temporário e resolvível. No Discord a pessoa não é banida: ganha o cargo "Exilado" (a tag).
# tipo 'ban' = o de sempre (Discord + jogo, permanente); tipo 'exilio' = só o jogo + cargo. expira_em em segundos Unix (0 = sem prazo).
MIGRACOES.append((
    29,
    """
ALTER TABLE banimentos ADD COLUMN tipo TEXT NOT NULL DEFAULT 'ban' CHECK (tipo IN ('ban', 'exilio'));
ALTER TABLE banimentos ADD COLUMN expira_em INTEGER NOT NULL DEFAULT 0;
CREATE INDEX ix_banimentos_expira ON banimentos (ativo, expira_em);
""",
))


# Permissões granulares por cargo (conceder ou negar sobre o padrão do nível), transparência administrativa com histórico de revisões e
# suspensão preventiva (exílio com prazo curto e reavaliação; não é declaração de culpa).
MIGRACOES.append((
    30,
    """
CREATE TABLE adm_permissoes (
    guild_id  INTEGER NOT NULL,
    role_id   INTEGER NOT NULL,
    permissao TEXT    NOT NULL,
    efeito    TEXT    NOT NULL CHECK (efeito IN ('conceder', 'negar')),
    por       TEXT    NOT NULL DEFAULT '',
    criado_em INTEGER NOT NULL,
    PRIMARY KEY (guild_id, role_id, permissao)
);

CREATE TABLE transparencia (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id      INTEGER NOT NULL,
    categoria     TEXT    NOT NULL,
    titulo        TEXT    NOT NULL,
    contexto      TEXT    NOT NULL,
    decisao       TEXT    NOT NULL,
    justificativa TEXT    NOT NULL,
    referencias   TEXT    NOT NULL DEFAULT '',
    situacao      TEXT    NOT NULL DEFAULT 'publicada' CHECK (situacao IN ('publicada', 'editada', 'retificada')),
    autor_id      INTEGER NOT NULL,
    canal_id      INTEGER NOT NULL DEFAULT 0,
    mensagem_id   INTEGER NOT NULL DEFAULT 0,
    criado_em     INTEGER NOT NULL,
    atualizado_em INTEGER NOT NULL
);
CREATE INDEX ix_transparencia ON transparencia (guild_id, id DESC);

-- Cada edição guarda o texto ANTERIOR e quem editou (nada se perde, nada se apaga).
CREATE TABLE transparencia_revisoes (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id   INTEGER NOT NULL REFERENCES transparencia (id),
    ator_id   INTEGER NOT NULL,
    tipo      TEXT    NOT NULL CHECK (tipo IN ('edicao', 'retificacao')),
    antes     TEXT    NOT NULL,
    depois    TEXT    NOT NULL,
    motivo    TEXT    NOT NULL DEFAULT '',
    criado_em INTEGER NOT NULL
);

ALTER TABLE banimentos ADD COLUMN preventiva INTEGER NOT NULL DEFAULT 0;
""",
))


# Painel do líder no canal do clã: foto do clã (nível, líder, membros e quem ainda não ligou a conta) guardada a cada sync, para o painel mostrar sem
# precisar perguntar ao jogo.
MIGRACOES.append((
    31,
    """
ALTER TABLE cla_discord ADD COLUMN resumo TEXT NOT NULL DEFAULT '{}';
""",
))


# Duelos (foto do ELO vinda do jogo, para o /perfil e o placar) e placar de abates PvP (contado das mortes que o jogo manda).
MIGRACOES.append((
    32,
    """
CREATE TABLE mc_duelos (
    guild_id   INTEGER NOT NULL,
    mc_id      TEXT    NOT NULL,
    nome       TEXT    NOT NULL,
    nome_norm  TEXT    NOT NULL,
    elo        INTEGER NOT NULL,
    v          INTEGER NOT NULL DEFAULT 0,
    d          INTEGER NOT NULL DEFAULT 0,
    divisao    TEXT    NOT NULL DEFAULT '',
    atualizado INTEGER NOT NULL,
    PRIMARY KEY (guild_id, mc_id)
);
CREATE INDEX ix_mc_duelos_elo ON mc_duelos (guild_id, elo DESC);
CREATE INDEX ix_mc_duelos_nome ON mc_duelos (guild_id, nome_norm);

CREATE TABLE mc_abates (
    guild_id   INTEGER NOT NULL,
    nome_norm  TEXT    NOT NULL,
    nome       TEXT    NOT NULL,
    kills      INTEGER NOT NULL DEFAULT 0,
    mortes     INTEGER NOT NULL DEFAULT 0,
    atualizado INTEGER NOT NULL,
    PRIMARY KEY (guild_id, nome_norm)
);
CREATE INDEX ix_mc_abates ON mc_abates (guild_id, kills DESC);
""",
))


# Painel do site (login com Discord): sessões (só o hash do segredo do cookie) e a preferência de perfil público.
MIGRACOES.append((
    33,
    """
CREATE TABLE site_sessoes (
    token_hash TEXT    PRIMARY KEY,
    guild_id   INTEGER NOT NULL,
    user_id    INTEGER NOT NULL,
    nome       TEXT    NOT NULL DEFAULT '',
    avatar     TEXT    NOT NULL DEFAULT '',
    csrf       TEXT    NOT NULL,
    criado_em  INTEGER NOT NULL,
    expira_em  INTEGER NOT NULL,
    ultimo     INTEGER NOT NULL
);
CREATE INDEX ix_site_sessoes_user ON site_sessoes (user_id);
CREATE INDEX ix_site_sessoes_expira ON site_sessoes (expira_em);

CREATE TABLE site_preferencias (
    guild_id   INTEGER NOT NULL,
    user_id    INTEGER NOT NULL,
    publico    INTEGER NOT NULL DEFAULT 1 CHECK (publico IN (0, 1)),
    atualizado INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id)
);
""",
))

# 34: Árvore de Talentos do site (o maior nível de cada habilidade, os talentos escolhidos e a versão que o jogo acompanha)
MIGRACOES.append((
    34,
    """
CREATE TABLE site_talentos (
    guild_id         INTEGER NOT NULL,
    user_id          INTEGER NOT NULL,
    niveis           TEXT    NOT NULL DEFAULT '{}',
    escolhas         TEXT    NOT NULL DEFAULT '{}',
    versao           INTEGER NOT NULL DEFAULT 0,
    redistribuido_em INTEGER NOT NULL DEFAULT 0,
    atualizado       INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id)
);
""",
))

# 35: as memórias da Kiza estavam cheias de fatos repetidos; recomeçam do zero com o sistema novo (fato parecido substitui o antigo)
MIGRACOES.append((
    35,
    """
DELETE FROM cerebro_memorias;
""",
))

# 36: o placar de kills e o de duelos passam a ser cópia fiel do jogo (o jogo manda os números dele): id do jogo, maior sequência,
# temporada e partidas na temporada
MIGRACOES.append((
    36,
    """
ALTER TABLE mc_abates ADD COLUMN mc_id TEXT NOT NULL DEFAULT '';
ALTER TABLE mc_abates ADD COLUMN seq_max INTEGER NOT NULL DEFAULT 0;
ALTER TABLE mc_duelos ADD COLUMN temporada INTEGER NOT NULL DEFAULT 0;
ALTER TABLE mc_duelos ADD COLUMN jogos_temporada INTEGER NOT NULL DEFAULT 0;
""",
))

# 37: Boosters do servidor (quem impulsiona no Discord): desde quando, até quando (0 = ainda impulsiona) e se o anúncio já saiu
MIGRACOES.append((
    37,
    """
CREATE TABLE boosters (
    guild_id INTEGER NOT NULL,
    user_id  INTEGER NOT NULL,
    desde    INTEGER NOT NULL,
    ate      INTEGER NOT NULL DEFAULT 0,
    avisado  INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, user_id)
);
""",
))

# 38: Cortes (casos de julgamento da equipe: canal próprio, provas, notas internas, sentenças com 2ª aprovação) e a fila de ações para o jogo
MIGRACOES.append((
    38,
    """
CREATE TABLE cortes (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id         INTEGER NOT NULL,
    numero           INTEGER NOT NULL,
    canal_id         INTEGER NOT NULL DEFAULT 0,
    incidente_id     INTEGER NOT NULL DEFAULT 0,
    acusado_nick     TEXT    NOT NULL,
    acusado_user_id  INTEGER NOT NULL DEFAULT 0,
    infracao         TEXT    NOT NULL,
    resumo           TEXT    NOT NULL DEFAULT '',
    estado           TEXT    NOT NULL DEFAULT 'aberta' CHECK (estado IN ('aberta', 'encerrada')),
    aberta_por       INTEGER NOT NULL,
    aberta_em        INTEGER NOT NULL,
    encerrada_por    INTEGER NOT NULL DEFAULT 0,
    encerrada_em     INTEGER NOT NULL DEFAULT 0,
    veredito         TEXT    NOT NULL DEFAULT '',
    UNIQUE (guild_id, numero)
);
CREATE INDEX idx_cortes_estado ON cortes (guild_id, estado);
CREATE INDEX idx_cortes_canal ON cortes (canal_id);

CREATE TABLE corte_sentencas (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    corte_id          INTEGER NOT NULL,
    medida            TEXT    NOT NULL,
    duracao_s         INTEGER NOT NULL DEFAULT 0,
    detalhes          TEXT    NOT NULL DEFAULT '',
    motivo            TEXT    NOT NULL,
    grave             INTEGER NOT NULL DEFAULT 0,
    estado            TEXT    NOT NULL DEFAULT 'proposta' CHECK (estado IN ('proposta', 'aprovada', 'recusada', 'aplicada', 'falhou', 'cancelada')),
    proposta_por      INTEGER NOT NULL,
    proposta_em       INTEGER NOT NULL,
    decidida_por      INTEGER NOT NULL DEFAULT 0,
    decidida_em       INTEGER NOT NULL DEFAULT 0,
    decisao_nota      TEXT    NOT NULL DEFAULT '',
    aplicada_em       INTEGER NOT NULL DEFAULT 0,
    resultado         TEXT    NOT NULL DEFAULT '',
    msg_aprovacao_id  INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX idx_sentencas_corte ON corte_sentencas (corte_id);

CREATE TABLE corte_provas (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    corte_id  INTEGER NOT NULL,
    autor_id  INTEGER NOT NULL,
    tipo      TEXT    NOT NULL CHECK (tipo IN ('link', 'texto')),
    conteudo  TEXT    NOT NULL,
    criada_em INTEGER NOT NULL
);
CREATE INDEX idx_provas_corte ON corte_provas (corte_id);

CREATE TABLE corte_notas (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    corte_id  INTEGER NOT NULL,
    autor_id  INTEGER NOT NULL,
    texto     TEXT    NOT NULL,
    criada_em INTEGER NOT NULL
);
CREATE INDEX idx_notas_corte ON corte_notas (corte_id);

CREATE TABLE acoes_jogo (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id         INTEGER NOT NULL,
    corte_id         INTEGER NOT NULL DEFAULT 0,
    sentenca_id      INTEGER NOT NULL DEFAULT 0,
    tipo             TEXT    NOT NULL,
    alvo_nome        TEXT    NOT NULL,
    dados            TEXT    NOT NULL DEFAULT '{}',
    estado           TEXT    NOT NULL DEFAULT 'pendente' CHECK (estado IN ('pendente', 'aplicada', 'falhou', 'cancelada')),
    criada_em        INTEGER NOT NULL,
    aplicada_em      INTEGER NOT NULL DEFAULT 0,
    resultado        TEXT    NOT NULL DEFAULT '',
    itens_removidos  TEXT    NOT NULL DEFAULT '[]'
);
CREATE INDEX idx_acoes_estado ON acoes_jogo (guild_id, estado, id);
""",
))

# 39: #negociações (fórum de anúncios de venda, compra e troca): um registro por anúncio, para limites, fechamento e arquivamento
MIGRACOES.append((
    39,
    """
CREATE TABLE negociacoes (
    thread_id   INTEGER PRIMARY KEY,
    guild_id    INTEGER NOT NULL,
    autor_id    INTEGER NOT NULL,
    tipo        TEXT    NOT NULL DEFAULT '',
    titulo      TEXT    NOT NULL DEFAULT '',
    estado      TEXT    NOT NULL DEFAULT 'aberto' CHECK (estado IN ('aberto', 'fechado', 'arquivado', 'recusado', 'removido')),
    criado_em   INTEGER NOT NULL,
    fechado_por INTEGER NOT NULL DEFAULT 0,
    fechado_em  INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX idx_negociacoes_autor ON negociacoes (guild_id, autor_id, estado);
CREATE INDEX idx_negociacoes_estado ON negociacoes (guild_id, estado, criado_em);
""",
))

# 40: Reengajamento da Kiza: ciclos de inatividade com até 10 mensagens próprias por pessoa e por ciclo (o contador vive aqui, não na memória)
MIGRACOES.append((
    40,
    """
CREATE TABLE saudade_ciclo (
    guild_id         INTEGER NOT NULL,
    user_id          INTEGER NOT NULL,
    ciclo            INTEGER NOT NULL,
    iniciado_em      INTEGER NOT NULL,
    estado           TEXT    NOT NULL DEFAULT 'ativo' CHECK (estado IN ('ativo', 'esgotado', 'respondeu', 'parado', 'encerrado')),
    motivo           TEXT    NOT NULL DEFAULT '',
    proprias         INTEGER NOT NULL DEFAULT 0,
    prontas          INTEGER NOT NULL DEFAULT 0,
    falhas_ia        INTEGER NOT NULL DEFAULT 0,
    ultimo_envio_em  INTEGER NOT NULL DEFAULT 0,
    retorno_em       INTEGER NOT NULL DEFAULT 0,
    exaustao_em      INTEGER NOT NULL DEFAULT 0,
    mensagens        TEXT    NOT NULL DEFAULT '[]',
    topicos          TEXT    NOT NULL DEFAULT '[]',
    PRIMARY KEY (guild_id, user_id, ciclo)
);
""",
))

# 41: Lista de servidores permitidos. Só 'casa' recebe o bot inteiro (loops, listeners, comandos, IA); 'parceiro' e 'pendente' só o que é de parceria.
MIGRACOES.append((
    41,
    """
CREATE TABLE servidores (
    guild_id    INTEGER PRIMARY KEY,
    tipo        TEXT    NOT NULL CHECK (tipo IN ('casa', 'parceiro', 'pendente')),
    nome        TEXT    NOT NULL DEFAULT '',
    origem      TEXT    NOT NULL DEFAULT '',
    criado_em   INTEGER NOT NULL,
    atualizado_em INTEGER NOT NULL
);
CREATE TABLE parcerias_estado (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);
""",
))

# 42: Sistema de parcerias (normal e mega): pedidos, códigos de vínculo (só o hash), destinos de divulgação com agendamento persistente,
# histórico de envios, prospecção e relatório mensal de convites (só contagens).
MIGRACOES.append((
    42,
    """
CREATE TABLE parcerias (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id              INTEGER,
    nome                  TEXT    NOT NULL,
    icone                 TEXT    NOT NULL DEFAULT '',
    responsavel_id        INTEGER NOT NULL DEFAULT 0,
    vinculado_por_id      INTEGER NOT NULL DEFAULT 0,
    modalidade            TEXT    NOT NULL DEFAULT 'normal' CHECK (modalidade IN ('normal', 'mega')),
    modalidade_pedida     TEXT    NOT NULL DEFAULT 'normal' CHECK (modalidade_pedida IN ('normal', 'mega')),
    status                TEXT    NOT NULL DEFAULT 'aguardando_vinculo'
                          CHECK (status IN ('solicitada', 'aguardando_vinculo', 'em_analise', 'ativa', 'pausada', 'recusada', 'encerrada', 'expirada')),
    promocao_pendente     INTEGER NOT NULL DEFAULT 0,
    descricao             TEXT    NOT NULL DEFAULT '',
    descricao_pendente    TEXT    NOT NULL DEFAULT '',
    convite               TEXT    NOT NULL DEFAULT '',
    convite_pendente      TEXT    NOT NULL DEFAULT '',
    convite_vulpus_codigo TEXT    NOT NULL DEFAULT '',
    canal_parceiro_id     INTEGER NOT NULL DEFAULT 0,
    canal_vulpus_id       INTEGER NOT NULL DEFAULT 0,
    kiza_presente         INTEGER NOT NULL DEFAULT 1,
    pontuacao             INTEGER NOT NULL DEFAULT 0,
    resumo                TEXT    NOT NULL DEFAULT '{}',
    membros_base          INTEGER NOT NULL DEFAULT 0,
    ticket_id             INTEGER NOT NULL DEFAULT 0,
    aprovacao_canal_id    INTEGER NOT NULL DEFAULT 0,
    aprovacao_msg_id      INTEGER NOT NULL DEFAULT 0,
    motivo                TEXT    NOT NULL DEFAULT '',
    nota                  TEXT    NOT NULL DEFAULT '',
    criado_por            INTEGER NOT NULL DEFAULT 0,
    criado_em             INTEGER NOT NULL,
    vinculado_em          INTEGER NOT NULL DEFAULT 0,
    aprovado_em           INTEGER NOT NULL DEFAULT 0,
    aprovado_por          INTEGER NOT NULL DEFAULT 0,
    forcada               INTEGER NOT NULL DEFAULT 0,
    forcada_por           INTEGER NOT NULL DEFAULT 0,
    forcada_em            INTEGER NOT NULL DEFAULT 0,
    forcada_motivo        TEXT    NOT NULL DEFAULT '',
    encerrado_em          INTEGER NOT NULL DEFAULT 0,
    revisao_proxima       INTEGER NOT NULL DEFAULT 0,
    revisado_em           INTEGER NOT NULL DEFAULT 0
);
-- um servidor não pode ter dois pedidos/parcerias vivos ao mesmo tempo (a trava é do banco, não só do código)
CREATE UNIQUE INDEX uq_parceria_guild_viva ON parcerias (guild_id)
    WHERE guild_id IS NOT NULL AND status IN ('em_analise', 'ativa', 'pausada');
CREATE INDEX idx_parcerias_status ON parcerias (status, modalidade);

CREATE TABLE parceria_codigos (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    parceria_id INTEGER NOT NULL REFERENCES parcerias (id),
    hash        TEXT    NOT NULL UNIQUE,
    criado_por  INTEGER NOT NULL DEFAULT 0,
    criado_em   INTEGER NOT NULL,
    expira_em   INTEGER NOT NULL,
    usado_em    INTEGER NOT NULL DEFAULT 0,
    usado_por   INTEGER NOT NULL DEFAULT 0,
    usado_guild INTEGER NOT NULL DEFAULT 0,
    revogado    INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE parceria_destinos (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    parceria_id       INTEGER NOT NULL REFERENCES parcerias (id),
    direcao           TEXT    NOT NULL CHECK (direcao IN ('vulpus_no_parceiro', 'parceiro_na_vulpus')),
    guild_id          INTEGER NOT NULL DEFAULT 0,
    canal_id          INTEGER NOT NULL DEFAULT 0,
    proximo_em        INTEGER NOT NULL DEFAULT 0,
    ultimo_envio      INTEGER NOT NULL DEFAULT 0,
    claim_token       TEXT    NOT NULL DEFAULT '',
    claim_ate         INTEGER NOT NULL DEFAULT 0,
    pausado           INTEGER NOT NULL DEFAULT 0,
    pausa_motivo      TEXT    NOT NULL DEFAULT '',
    erro_ultimo       TEXT    NOT NULL DEFAULT '',
    erro_em           INTEGER NOT NULL DEFAULT 0,
    ultimos_templates TEXT    NOT NULL DEFAULT '[]',
    UNIQUE (parceria_id, direcao)
);
CREATE INDEX idx_parceria_destinos_proximo ON parceria_destinos (proximo_em);

CREATE TABLE parceria_envios (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    parceria_id INTEGER NOT NULL,
    direcao     TEXT    NOT NULL,
    guild_id    INTEGER NOT NULL DEFAULT 0,
    canal_id    INTEGER NOT NULL DEFAULT 0,
    template    TEXT    NOT NULL DEFAULT '',
    resultado   TEXT    NOT NULL,
    erro        TEXT    NOT NULL DEFAULT '',
    criado_em   INTEGER NOT NULL
);
CREATE INDEX idx_parceria_envios_parceria ON parceria_envios (parceria_id, id DESC);
CREATE INDEX idx_parceria_envios_dia ON parceria_envios (resultado, criado_em);

CREATE TABLE parceria_prospeccao (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    nome                TEXT    NOT NULL,
    contato_por         TEXT    NOT NULL DEFAULT '',
    canal_contato       TEXT    NOT NULL DEFAULT '',
    status              TEXT    NOT NULL DEFAULT 'contatado'
                        CHECK (status IN ('contatado', 'interessado', 'em_analise', 'fechado', 'descartado')),
    nota                TEXT    NOT NULL DEFAULT '',
    lembrete_em         INTEGER NOT NULL DEFAULT 0,
    lembrete_enviado_em INTEGER NOT NULL DEFAULT 0,
    parceria_id         INTEGER NOT NULL DEFAULT 0,
    criado_por          INTEGER NOT NULL DEFAULT 0,
    criado_em           INTEGER NOT NULL,
    atualizado_em       INTEGER NOT NULL
);

-- só contagens: quantas pessoas entraram pelo convite rastreado de cada mega parceria, por mês ('AAAA-MM')
CREATE TABLE parceria_entradas (
    parceria_id INTEGER NOT NULL,
    mes         TEXT    NOT NULL,
    entradas    INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (parceria_id, mes)
);
CREATE TABLE parceria_relatorios (
    parceria_id         INTEGER NOT NULL,
    mes                 TEXT    NOT NULL,
    entradas            INTEGER NOT NULL DEFAULT 0,
    equipe_enviado_em   INTEGER NOT NULL DEFAULT 0,
    parceiro_enviado_em INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (parceria_id, mes)
);
""",
))

# 43: Portal do parceiro no site (rascunho salvo, imagens, servidores que a pessoa gerencia), post por parceiro no canal de parcerias
# (cartão aprovado + pendente, id da mensagem para renovar) e páginas personalizadas (parceiro e Kitsune) com denúncias.
MIGRACOES.append((
    43,
    """
-- servidores que a pessoa gerencia (vindos do OAuth `guilds` a cada login do portal): só id, nome, ícone e se gerencia
CREATE TABLE parceria_user_guilds (
    user_id       INTEGER NOT NULL,
    guild_id      INTEGER NOT NULL,
    nome          TEXT    NOT NULL DEFAULT '',
    icone         TEXT    NOT NULL DEFAULT '',
    gerencia      INTEGER NOT NULL DEFAULT 0,
    atualizado_em INTEGER NOT NULL,
    PRIMARY KEY (user_id, guild_id)
);

-- rascunho do assistente (um por servidor); `dados` é um JSON validado no servidor
CREATE TABLE parceria_rascunhos (
    guild_id      INTEGER PRIMARY KEY,
    user_id       INTEGER NOT NULL,
    dados         TEXT    NOT NULL DEFAULT '{}',
    etapa         INTEGER NOT NULL DEFAULT 1,
    criado_em     INTEGER NOT NULL,
    atualizado_em INTEGER NOT NULL
);

-- imagens enviadas pelo site (banner e logo); só viram públicas depois de aprovadas
CREATE TABLE parceria_imagens (
    id         TEXT    PRIMARY KEY,
    guild_id   INTEGER NOT NULL,
    user_id    INTEGER NOT NULL,
    tipo       TEXT    NOT NULL CHECK (tipo IN ('banner', 'logo')),
    mime       TEXT    NOT NULL,
    dados      BLOB    NOT NULL,
    aprovada   INTEGER NOT NULL DEFAULT 0,
    criada_em  INTEGER NOT NULL
);
CREATE INDEX ix_parceria_imagens_guild ON parceria_imagens (guild_id);

-- mensagens da equipe e marcos que o parceiro vê no portal
CREATE TABLE parceria_historico (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id    INTEGER NOT NULL,
    parceria_id INTEGER NOT NULL DEFAULT 0,
    texto       TEXT    NOT NULL,
    quando      INTEGER NOT NULL
);
CREATE INDEX ix_parceria_historico_guild ON parceria_historico (guild_id, quando);

-- cartão público (aprovado) e edição aguardando aprovação; post no canal de parcerias (para renovar sem duplicar)
ALTER TABLE parcerias ADD COLUMN cartao           TEXT    NOT NULL DEFAULT '{}';
ALTER TABLE parcerias ADD COLUMN cartao_pendente  TEXT    NOT NULL DEFAULT '{}';
ALTER TABLE parcerias ADD COLUMN post_canal_id    INTEGER NOT NULL DEFAULT 0;
ALTER TABLE parcerias ADD COLUMN post_msg_id      INTEGER NOT NULL DEFAULT 0;
ALTER TABLE parcerias ADD COLUMN postado_em       INTEGER NOT NULL DEFAULT 0;
ALTER TABLE parcerias ADD COLUMN renovado_em      INTEGER NOT NULL DEFAULT 0;
ALTER TABLE parcerias ADD COLUMN origem           TEXT    NOT NULL DEFAULT 'discord';

-- páginas personalizadas (um motor só): `dados` = tema, fonte, cor, fundo, título, bio e blocos (JSON validado)
CREATE TABLE paginas (
    slug          TEXT    PRIMARY KEY,
    tipo          TEXT    NOT NULL CHECK (tipo IN ('parceiro', 'kitsune')),
    user_id       INTEGER NOT NULL,
    guild_id      INTEGER NOT NULL DEFAULT 0,
    status        TEXT    NOT NULL DEFAULT 'rascunho' CHECK (status IN ('rascunho', 'pendente', 'publicada', 'derrubada')),
    dados         TEXT    NOT NULL DEFAULT '{}',
    motivo        TEXT    NOT NULL DEFAULT '',
    criado_em     INTEGER NOT NULL,
    atualizado_em INTEGER NOT NULL,
    publicada_em  INTEGER NOT NULL DEFAULT 0
);
CREATE UNIQUE INDEX uq_paginas_dono ON paginas (tipo, user_id, guild_id);

CREATE TABLE pagina_denuncias (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    slug       TEXT    NOT NULL,
    motivo     TEXT    NOT NULL DEFAULT '',
    ip_hash    TEXT    NOT NULL DEFAULT '',
    criada_em  INTEGER NOT NULL,
    resolvida  INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_pagina_denuncias_slug ON pagina_denuncias (slug, resolvida);
""",
))

# 44: Páginas v2 (plataforma de perfis): mídia dos usuários (arquivos no volume), analytics (só contagens, sem IP), aliases, modelos
# (templates), favoritos, mural de visitas e badges concedidos pela equipe.
MIGRACOES.append((
    44,
    """
CREATE TABLE midias (
    id        TEXT    PRIMARY KEY,
    user_id   INTEGER NOT NULL,
    tipo      TEXT    NOT NULL CHECK (tipo IN ('imagem', 'gif', 'video', 'audio', 'fonte', 'cursor')),
    mime      TEXT    NOT NULL,
    nome      TEXT    NOT NULL DEFAULT '',
    pasta     TEXT    NOT NULL DEFAULT '',
    tamanho   INTEGER NOT NULL DEFAULT 0,
    largura   INTEGER NOT NULL DEFAULT 0,
    altura    INTEGER NOT NULL DEFAULT 0,
    arquivo   TEXT    NOT NULL,
    criada_em INTEGER NOT NULL
);
CREATE INDEX ix_midias_user ON midias (user_id, tipo);

-- analytics: só contagens por dia. Nada de IP guardado: o "visitante único do dia" é um hash que some depois de 2 dias.
CREATE TABLE pagina_dia (slug TEXT NOT NULL, dia TEXT NOT NULL, views INTEGER NOT NULL DEFAULT 0, unicos INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (slug, dia));
CREATE TABLE pagina_unicos (slug TEXT NOT NULL, dia TEXT NOT NULL, hash TEXT NOT NULL, PRIMARY KEY (slug, dia, hash));
CREATE TABLE pagina_cliques (slug TEXT NOT NULL, dia TEXT NOT NULL, link TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (slug, dia, link));
CREATE TABLE pagina_refs (slug TEXT NOT NULL, dia TEXT NOT NULL, host TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (slug, dia, host));
CREATE TABLE pagina_disp (slug TEXT NOT NULL, dia TEXT NOT NULL, disp TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (slug, dia, disp));

CREATE TABLE pagina_aliases (alias TEXT PRIMARY KEY, slug TEXT NOT NULL, criado_em INTEGER NOT NULL);
CREATE INDEX ix_pagina_aliases_slug ON pagina_aliases (slug);

CREATE TABLE pagina_templates (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL,
    nome          TEXT    NOT NULL,
    descricao     TEXT    NOT NULL DEFAULT '',
    tags          TEXT    NOT NULL DEFAULT '[]',
    visibilidade  TEXT    NOT NULL DEFAULT 'privado' CHECK (visibilidade IN ('publico', 'nao_listado', 'privado')),
    dados         TEXT    NOT NULL DEFAULT '{}',
    imagem        TEXT    NOT NULL DEFAULT '',
    usos          INTEGER NOT NULL DEFAULT 0,
    criado_em     INTEGER NOT NULL,
    atualizado_em INTEGER NOT NULL
);
CREATE TABLE pagina_template_fav (user_id INTEGER NOT NULL, template_id INTEGER NOT NULL, PRIMARY KEY (user_id, template_id));
CREATE TABLE pagina_favoritos (user_id INTEGER NOT NULL, slug TEXT NOT NULL, criado_em INTEGER NOT NULL, PRIMARY KEY (user_id, slug));

CREATE TABLE pagina_mural (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    slug       TEXT    NOT NULL,
    autor_id   INTEGER NOT NULL,
    autor_nome TEXT    NOT NULL DEFAULT '',
    texto      TEXT    NOT NULL,
    criado_em  INTEGER NOT NULL,
    oculto     INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_pagina_mural_slug ON pagina_mural (slug, oculto, id DESC);

CREATE TABLE badges_concedidos (
    user_id INTEGER NOT NULL,
    badge   TEXT    NOT NULL,
    motivo  TEXT    NOT NULL DEFAULT '',
    por     INTEGER NOT NULL DEFAULT 0,
    em      INTEGER NOT NULL,
    PRIMARY KEY (user_id, badge)
);

ALTER TABLE paginas ADD COLUMN publico INTEGER NOT NULL DEFAULT 0;
""",
))

MIGRACOES.append((
    45,
    """
-- medalhas = cargos do Discord que viram selo verificado na página (a equipe escolhe o cargo no /setup)
CREATE TABLE medalhas_cargo (
    guild_id  INTEGER NOT NULL,
    role_id   INTEGER NOT NULL,
    rotulo    TEXT    NOT NULL,
    emoji     TEXT    NOT NULL DEFAULT '🎖️',
    descricao TEXT    NOT NULL DEFAULT '',
    criado_em INTEGER NOT NULL,
    PRIMARY KEY (guild_id, role_id)
);
""",
))

MIGRACOES.append((
    46,
    """
-- a música das páginas passa a tocar sozinha (depois do clique no portão): quem já tinha faixas e o "tocar sozinho" desligado ganha ele ligado;
-- cada pessoa continua podendo desligar no editor
UPDATE paginas SET dados = json_set(dados, '$.rascunho.v2.musica.autoplay', json('true'))
 WHERE json_valid(dados) AND json_extract(dados, '$.rascunho.v2.musica.autoplay') = 0
   AND json_array_length(json_extract(dados, '$.rascunho.v2.musica.faixas')) > 0;
UPDATE paginas SET dados = json_set(dados, '$.publicado.v2.musica.autoplay', json('true'))
 WHERE json_valid(dados) AND json_extract(dados, '$.publicado.v2.musica.autoplay') = 0
   AND json_array_length(json_extract(dados, '$.publicado.v2.musica.faixas')) > 0;
""",
))

MIGRACOES.append((
    47,
    """
-- curtidas das páginas (as "favoritas" viram curtidas com contagem pública): contar por página precisa de índice
CREATE INDEX IF NOT EXISTS ix_pagina_favoritos_slug ON pagina_favoritos (slug);
""",
))

MIGRACOES.append((
    48,
    """
-- parcerias v2 (tudo DESLIGADO por padrão para quem já é parceiro): cartão da VULPUS também no servidor do parceiro, canal da Kiza (conversa)
-- e aviso de canal sem movimento
ALTER TABLE parcerias ADD COLUMN cartao_nos_dois INTEGER NOT NULL DEFAULT 0;
ALTER TABLE parcerias ADD COLUMN post_parceiro_canal_id INTEGER NOT NULL DEFAULT 0;
ALTER TABLE parcerias ADD COLUMN post_parceiro_msg_id INTEGER NOT NULL DEFAULT 0;
ALTER TABLE parcerias ADD COLUMN kiza_canal_id INTEGER NOT NULL DEFAULT 0;
ALTER TABLE parcerias ADD COLUMN movimento_aviso_em INTEGER NOT NULL DEFAULT 0;
""",
))

MIGRACOES.append((
    49,
    """
-- Painel da Kiza: módulos por servidor (TODOS desligados por padrão: sem linha = desligado) e registro de quem mudou o quê
CREATE TABLE kiza_modulos (
    guild_id       INTEGER NOT NULL,
    chave          TEXT    NOT NULL,
    ligada         INTEGER NOT NULL DEFAULT 0,
    config         TEXT    NOT NULL DEFAULT '{}',
    atualizado_por INTEGER NOT NULL DEFAULT 0,
    atualizado_em  INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, chave)
);
CREATE TABLE kiza_auditoria (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id INTEGER NOT NULL,
    user_id  INTEGER NOT NULL,
    chave    TEXT    NOT NULL,
    antes    TEXT    NOT NULL DEFAULT '{}',
    depois   TEXT    NOT NULL DEFAULT '{}',
    quando   INTEGER NOT NULL
);
CREATE INDEX idx_kiza_auditoria ON kiza_auditoria (guild_id, id DESC);
""",
))

MIGRACOES.append((
    50,
    """
-- limpeza de inativos (SÓ relatório nesta versão): quem a equipe marcou para nunca entrar na lista
CREATE TABLE limpeza_isentos (
    guild_id INTEGER NOT NULL,
    user_id  INTEGER NOT NULL,
    por_id   INTEGER NOT NULL DEFAULT 0,
    quando   INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id)
);
""",
))


MIGRACOES.append((
    51,
    """
-- chave de IA PRÓPRIA do servidor ("traga a sua chave"): guardada SÓ cifrada (utils/cofre.py); a chave nunca volta para a tela
CREATE TABLE kiza_chaves_ia (
    guild_id      INTEGER PRIMARY KEY,
    provedor      TEXT    NOT NULL DEFAULT 'anthropic',
    chave_cifrada TEXT    NOT NULL,
    ultimos4      TEXT    NOT NULL DEFAULT '',
    salvo_por     INTEGER NOT NULL DEFAULT 0,
    salvo_em      INTEGER NOT NULL DEFAULT 0,
    estado        TEXT    NOT NULL DEFAULT 'nao_testada' CHECK (estado IN ('nao_testada', 'ok', 'invalida', 'sem_saldo', 'revogada')),
    testada_em    INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE kiza_ia_uso (
    guild_id  INTEGER NOT NULL,
    mes       TEXT    NOT NULL,
    centavos  REAL    NOT NULL DEFAULT 0,
    respostas INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, mes)
);
""",
))

MIGRACOES.append((
    52,
    """
-- perguntas do dia (módulo do painel, desligado por padrão): o que foi enviado e os votos (só o id de quem votou e a opção)
CREATE TABLE perguntas_envios (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id    INTEGER NOT NULL,
    dia         TEXT    NOT NULL,
    pergunta    INTEGER NOT NULL,
    mensagem_id INTEGER NOT NULL DEFAULT 0,
    criado_em   INTEGER NOT NULL
);
CREATE INDEX idx_perguntas_envios ON perguntas_envios (guild_id, dia);
CREATE INDEX idx_perguntas_envios_msg ON perguntas_envios (guild_id, mensagem_id);
CREATE TABLE perguntas_votos (
    guild_id    INTEGER NOT NULL,
    mensagem_id INTEGER NOT NULL,
    user_id     INTEGER NOT NULL,
    opcao       INTEGER NOT NULL,
    PRIMARY KEY (guild_id, mensagem_id, user_id)
);
""",
))

MIGRACOES.append((
    53,
    """
-- embeds criados no Painel da Kiza (editor visual): o conteúdo validado fica em JSON; publicar manda uma mensagem nova no canal escolhido
CREATE TABLE kiza_embeds (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id       INTEGER NOT NULL,
    nome           TEXT    NOT NULL,
    dados          TEXT    NOT NULL DEFAULT '{}',
    atualizado_por INTEGER NOT NULL DEFAULT 0,
    atualizado_em  INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX idx_kiza_embeds ON kiza_embeds (guild_id, atualizado_em DESC);
""",
))

MIGRACOES.append((
    54,
    """
-- JORNADA VULPUS: daily com sequência, Shards (moeda própria, separada das Caudas), Selos de Proteção, conquistas e loja
CREATE TABLE jornada_perfis (
    guild_id       INTEGER NOT NULL,
    user_id        INTEGER NOT NULL,
    streak         INTEGER NOT NULL DEFAULT 0,
    recorde        INTEGER NOT NULL DEFAULT 0,
    ultimo_dia     TEXT    NOT NULL DEFAULT '',
    primeiro_dia   TEXT    NOT NULL DEFAULT '',
    shards         INTEGER NOT NULL DEFAULT 0 CHECK (shards >= 0),
    protecoes      INTEGER NOT NULL DEFAULT 0 CHECK (protecoes >= 0),
    total_resgates INTEGER NOT NULL DEFAULT 0,
    criado_em      INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, user_id)
);
-- um dia por pessoa: a chave primária é a trava contra resgate duplicado
CREATE TABLE jornada_dias (
    guild_id  INTEGER NOT NULL,
    user_id   INTEGER NOT NULL,
    dia       TEXT    NOT NULL,
    resultado TEXT    NOT NULL CHECK (resultado IN ('resgatou', 'protegido')),
    PRIMARY KEY (guild_id, user_id, dia)
);
CREATE TABLE jornada_conquistas (
    guild_id INTEGER NOT NULL,
    user_id  INTEGER NOT NULL,
    dia      INTEGER NOT NULL,
    em       INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id, dia)
);
CREATE TABLE jornada_posse (
    guild_id INTEGER NOT NULL,
    user_id  INTEGER NOT NULL,
    item     TEXT    NOT NULL,
    qtd      INTEGER NOT NULL DEFAULT 1,
    equipado INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, user_id, item)
);
CREATE TABLE jornada_compras (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id  INTEGER NOT NULL,
    user_id   INTEGER NOT NULL,
    item      TEXT    NOT NULL,
    preco     INTEGER NOT NULL,
    criado_em INTEGER NOT NULL
);
CREATE TABLE jornada_historico (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id  INTEGER NOT NULL,
    user_id   INTEGER NOT NULL,
    tipo      TEXT    NOT NULL,
    texto     TEXT    NOT NULL DEFAULT '',
    shards    INTEGER NOT NULL DEFAULT 0,
    streak    INTEGER NOT NULL DEFAULT 0,
    dia       TEXT    NOT NULL DEFAULT '',
    ator      INTEGER NOT NULL DEFAULT 0,
    criado_em INTEGER NOT NULL
);
CREATE INDEX idx_jornada_historico ON jornada_historico (guild_id, user_id, id DESC);
CREATE INDEX idx_jornada_compras ON jornada_compras (guild_id, user_id);
""",
))


MIGRACOES.append((
    55,
    """
-- CANAL DO INSTAGRAM: cada pessoa liga o @ do próprio perfil (um @ por pessoa, e um @ só pode estar ligado a uma pessoa por servidor);
-- os posts são mensagens da Kiza no canal; curtida e denúncia valem uma por pessoa
CREATE TABLE instagram_vinculos (
    guild_id  INTEGER NOT NULL,
    user_id   INTEGER NOT NULL,
    usuario   TEXT    NOT NULL,
    criado_em INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id)
);
CREATE UNIQUE INDEX idx_instagram_usuario ON instagram_vinculos (guild_id, usuario);
CREATE TABLE instagram_posts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id    INTEGER NOT NULL,
    user_id     INTEGER NOT NULL,
    usuario     TEXT    NOT NULL DEFAULT '',
    legenda     TEXT    NOT NULL DEFAULT '',
    link        TEXT    NOT NULL DEFAULT '',
    canal_id    INTEGER NOT NULL DEFAULT 0,
    mensagem_id INTEGER NOT NULL DEFAULT 0,
    estado      TEXT    NOT NULL DEFAULT 'ativo' CHECK (estado IN ('ativo', 'removido')),
    removido_por INTEGER NOT NULL DEFAULT 0,
    motivo      TEXT    NOT NULL DEFAULT '',
    criado_em   INTEGER NOT NULL
);
CREATE INDEX idx_instagram_posts ON instagram_posts (guild_id, user_id, id DESC);
CREATE TABLE instagram_curtidas (
    post_id   INTEGER NOT NULL,
    user_id   INTEGER NOT NULL,
    criado_em INTEGER NOT NULL,
    PRIMARY KEY (post_id, user_id)
);
CREATE TABLE instagram_denuncias (
    post_id   INTEGER NOT NULL,
    user_id   INTEGER NOT NULL,
    criado_em INTEGER NOT NULL,
    PRIMARY KEY (post_id, user_id)
);
""",
))

MIGRACOES.append((
    56,
    """
-- INSTAGRAM: o vínculo agora precisa de APROVAÇÃO da equipe (a pessoa coloca um código na bio e a equipe confere), para ninguém assumir o @ de outra pessoa.
-- O @ só é exclusivo entre os APROVADOS (um pedido pendente não trava o @ de ninguém).
ALTER TABLE instagram_vinculos ADD COLUMN estado TEXT NOT NULL DEFAULT 'pendente';
ALTER TABLE instagram_vinculos ADD COLUMN codigo TEXT NOT NULL DEFAULT '';
ALTER TABLE instagram_vinculos ADD COLUMN decidido_por INTEGER NOT NULL DEFAULT 0;
DROP INDEX idx_instagram_usuario;
CREATE UNIQUE INDEX idx_instagram_usuario ON instagram_vinculos (guild_id, usuario) WHERE estado = 'aprovado';
""",
))

MIGRACOES.append((
    57,
    """
-- /perfilconfig: o que cada pessoa quer mostrar no cartão do /perfil (frase, Instagram aprovado, tempo de jogo)
CREATE TABLE perfil_config (
    guild_id          INTEGER NOT NULL,
    user_id           INTEGER NOT NULL,
    bio               TEXT    NOT NULL DEFAULT '',
    mostrar_instagram INTEGER NOT NULL DEFAULT 1 CHECK (mostrar_instagram IN (0, 1)),
    mostrar_jogo      INTEGER NOT NULL DEFAULT 1 CHECK (mostrar_jogo IN (0, 1)),
    atualizado_em     INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, user_id)
);
""",
))

MIGRACOES.append((
    58,
    """
-- MORTES EM GERAL de cada jogador (o /perfil mostra). O JOGO é a fonte da verdade: cada evento de morte traz o total que o jogo guarda do jogador;
-- aqui se guarda esse total e a contagem por causa (JSON). Quem ainda não morreu desde esta versão fica sem registro.
CREATE TABLE mc_mortes (
    guild_id   INTEGER NOT NULL,
    nome_norm  TEXT    NOT NULL,
    nome       TEXT    NOT NULL,
    total      INTEGER NOT NULL DEFAULT 0,
    causas     TEXT    NOT NULL DEFAULT '{}',
    ultima_causa TEXT  NOT NULL DEFAULT '',
    ultima_em  INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, nome_norm)
);
""",
))

MIGRACOES.append((
    59,
    """
-- INSTAGRAM AUTOMÁTICO (login oficial do Instagram): a pessoa autoriza e a Kiza reposta os posts novos dela no canal.
-- O token fica CIFRADO (cofre). `ultimo_ts` = o post mais novo já visto (ao conectar, o que já existia NÃO é repostado).
CREATE TABLE instagram_contas (
    guild_id       INTEGER NOT NULL,
    user_id        INTEGER NOT NULL,
    ig_user_id     TEXT    NOT NULL,
    usuario        TEXT    NOT NULL,
    tipo           TEXT    NOT NULL DEFAULT '',
    token          TEXT    NOT NULL,
    token_expira   INTEGER NOT NULL,
    token_renovado INTEGER NOT NULL,
    auto           INTEGER NOT NULL DEFAULT 1 CHECK (auto IN (0, 1)),
    ultimo_ts      INTEGER NOT NULL DEFAULT 0,
    falhas         INTEGER NOT NULL DEFAULT 0,
    erro           TEXT    NOT NULL DEFAULT '',
    conectada_em   INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id)
);
CREATE UNIQUE INDEX idx_instagram_conta_ig ON instagram_contas (guild_id, ig_user_id);
-- pedidos de conexão em andamento (o state do OAuth, de uso único e curto)
CREATE TABLE instagram_oauth (
    state     TEXT    PRIMARY KEY,
    guild_id  INTEGER NOT NULL,
    user_id   INTEGER NOT NULL,
    criado_em INTEGER NOT NULL
);
ALTER TABLE instagram_posts ADD COLUMN ig_media_id TEXT NOT NULL DEFAULT '';
CREATE UNIQUE INDEX idx_instagram_media ON instagram_posts (guild_id, ig_media_id) WHERE ig_media_id <> '';
""",
))

MIGRACOES.append((
    60,
    """
-- REDE DA KIZA: em quais servidores (a casa e os parceiros Mega) a Kiza já conversou com cada pessoa. Serve só para ela dizer "te vi lá no X".
-- Guarda só o nome do servidor e a data; nada do que foi dito. /memoria esquecer apaga também isto.
CREATE TABLE cerebro_vistos (
    user_id   INTEGER NOT NULL,
    guild_id  INTEGER NOT NULL,
    nome      TEXT    NOT NULL,
    ultimo_em INTEGER NOT NULL,
    PRIMARY KEY (user_id, guild_id)
);
""",
))

MIGRACOES.append((
    61,
    """
-- SILÊNCIOS (mute) DO JOGO: espelho dos silêncios que a equipe aplica no Minecraft. O jogo é quem aplica; o bot só REGISTRA (caso, auditoria, log)
-- e usa a lista para barrar o chat do Discord -> jogo de quem está silenciado. Nada se apaga: o fim do silêncio é uma marca (ativo = 0).
-- Identidade: user_id (Discord ligado, 0 = não sabemos), mc_id (id da conta, '' = não sabemos) e mc_nome_norm (nick normalizado).
CREATE TABLE mc_mutes (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id         INTEGER NOT NULL,
    mc_id            TEXT    NOT NULL DEFAULT '',
    mc_nome          TEXT    NOT NULL DEFAULT '',
    mc_nome_norm     TEXT    NOT NULL DEFAULT '',
    user_id          INTEGER NOT NULL DEFAULT 0,
    motivo           TEXT    NOT NULL DEFAULT '',
    aplicado_por     TEXT    NOT NULL DEFAULT '',
    caso_numero      INTEGER NOT NULL DEFAULT 0,
    criado_em        INTEGER NOT NULL,
    expira_em        INTEGER NOT NULL,
    ativo            INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0, 1)),
    encerrado_em     INTEGER NOT NULL DEFAULT 0,
    encerrado_por    TEXT    NOT NULL DEFAULT '',
    encerrado_motivo TEXT    NOT NULL DEFAULT ''
);
CREATE INDEX ix_mc_mutes_ativos ON mc_mutes (guild_id, ativo, expira_em);
CREATE INDEX ix_mc_mutes_nome   ON mc_mutes (guild_id, mc_nome_norm);
CREATE INDEX ix_mc_mutes_user   ON mc_mutes (guild_id, user_id);

-- EVENTOS DO JOGO JÁ PROCESSADOS (idempotência): o jogo repete o pedido até o bot aceitar; a chave de cada pedido entra aqui uma vez só.
-- estado: 'em_curso' (reservada; se o bot cair no meio, vence em 2 min e a repetição reprocessa) ou 'ok' (concluída: repetir é inofensivo).
CREATE TABLE mc_eventos_vistos (
    guild_id  INTEGER NOT NULL,
    chave     TEXT    NOT NULL,
    tipo      TEXT    NOT NULL,
    estado    TEXT    NOT NULL DEFAULT 'em_curso' CHECK (estado IN ('em_curso', 'ok')),
    criado_em INTEGER NOT NULL,
    PRIMARY KEY (guild_id, chave)
);
""",
))

MIGRACOES.append((
    62,
    """
-- ATELIÊ DA TOCA. Medalhas: quais a pessoa TEM e se está EXIBINDO (esconder = tirar o cargo da vista sem perder o direito). Só cosmético.
CREATE TABLE atelie_medalhas (
    guild_id INTEGER NOT NULL,
    user_id  INTEGER NOT NULL,
    role_id  INTEGER NOT NULL,
    exibindo INTEGER NOT NULL DEFAULT 1 CHECK (exibindo IN (0, 1)),
    desde    INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id, role_id)
);
-- Cargo pessoal de Apoiador, Kitsune e Booster (nome, cor, degradê, holográfico, ícone). Sem permissões, sempre.
CREATE TABLE atelie_cargos (
    guild_id      INTEGER NOT NULL,
    user_id       INTEGER NOT NULL,
    role_id       INTEGER NOT NULL,
    nome          TEXT    NOT NULL,
    cor1          INTEGER NOT NULL,
    cor2          INTEGER NOT NULL DEFAULT 0,
    holo          INTEGER NOT NULL DEFAULT 0 CHECK (holo IN (0, 1)),
    icone         TEXT    NOT NULL DEFAULT '',
    criado_em     INTEGER NOT NULL,
    atualizado_em INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id)
);
""",
))

MIGRACOES.append((
    63,
    """
-- CALLMAKER: calls de voz temporárias criadas pelos membros (nível 5+). O canal de voz é a verdade das permissões; aqui ficam dono, modo e as listas.
CREATE TABLE calls (
    guild_id    INTEGER NOT NULL,
    canal_id    INTEGER NOT NULL,
    dono_id     INTEGER NOT NULL,
    modo        TEXT    NOT NULL DEFAULT 'aberta' CHECK (modo IN ('aberta', 'fechada')),
    tema        TEXT    NOT NULL DEFAULT 'resenha',
    titulo      TEXT    NOT NULL,
    clas        TEXT    NOT NULL DEFAULT '[]',
    convidados  TEXT    NOT NULL DEFAULT '[]',
    bloqueados  TEXT    NOT NULL DEFAULT '[]',
    criado_em   INTEGER NOT NULL,
    vazio_desde INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, canal_id)
);
CREATE INDEX ix_calls_dono ON calls (guild_id, dono_id);
""",
))

MIGRACOES.append((
    64,
    """
-- ATELIÊ: aparência do cartão de /perfil escolhida pela pessoa (cor do nome, cena de fundo e tom da madeira). Vazio/0 = padrão.
CREATE TABLE perfil_visual (
    guild_id INTEGER NOT NULL,
    user_id  INTEGER NOT NULL,
    cor_nome INTEGER NOT NULL DEFAULT 0,
    cena     TEXT    NOT NULL DEFAULT '',
    tom      TEXT    NOT NULL DEFAULT '',
    PRIMARY KEY (guild_id, user_id)
);
""",
))

MIGRACOES.append((
    65,
    """
-- TAG DA TOCA: quem já recebeu o presente por usar a tag do servidor (uma vez por pessoa)
CREATE TABLE tag_bonus (
    guild_id     INTEGER NOT NULL,
    user_id      INTEGER NOT NULL,
    recebido_em  INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id)
);
""",
))

MIGRACOES.append((
    66,
    """
-- VULPUS: FORGOTTEN DEPTHS (Daily Aventura): partidas, consumo diário de Caudas e recordes
CREATE TABLE aventura_partidas (
    id               TEXT PRIMARY KEY,
    guild_id         INTEGER NOT NULL,
    user_id          INTEGER NOT NULL,
    modo             TEXT NOT NULL,                 -- 'daily' (consome o Daily do dia) ou 'livre' (treino, sem Caudas)
    dia              TEXT NOT NULL,                 -- dia (America/Sao_Paulo) em que começou
    semente          INTEGER NOT NULL,
    estado           TEXT NOT NULL,                 -- ativa | extraida | morte | vitoria | expirada
    criado_em        INTEGER NOT NULL,
    ultimo_ckpt      INTEGER NOT NULL,              -- ms do último checkpoint (anti-pressa)
    encerrado_em     INTEGER NOT NULL DEFAULT 0,
    expira_em        INTEGER NOT NULL,
    limpas           TEXT NOT NULL DEFAULT '[]',
    reliquias        TEXT NOT NULL DEFAULT '[]',
    hp               INTEGER NOT NULL DEFAULT 6,
    hp_max           INTEGER NOT NULL DEFAULT 6,
    inimigos         INTEGER NOT NULL DEFAULT 0,
    tesouros         INTEGER NOT NULL DEFAULT 0,
    acumulado        INTEGER NOT NULL DEFAULT 0,    -- Caudas temporárias
    garantido        INTEGER NOT NULL DEFAULT 0,    -- Caudas pagas ao fechar
    perdido          INTEGER NOT NULL DEFAULT 0,    -- Caudas perdidas (morte ou tempo)
    limitado         INTEGER NOT NULL DEFAULT 0,    -- passou do teto do dia
    daily_liquidado  INTEGER NOT NULL DEFAULT 0     -- 1 = Daily tradicional (Caudas base e Jornada) já pago por essa partida
);
CREATE INDEX idx_aventura_user ON aventura_partidas (guild_id, user_id, estado);
CREATE INDEX idx_aventura_dia ON aventura_partidas (guild_id, user_id, modo, dia);
CREATE UNIQUE INDEX idx_aventura_uma_ativa ON aventura_partidas (guild_id, user_id) WHERE estado = 'ativa';
CREATE UNIQUE INDEX idx_aventura_um_daily ON aventura_partidas (guild_id, user_id, dia) WHERE modo = 'daily';
CREATE TABLE aventura_dia (
    guild_id  INTEGER NOT NULL,
    user_id   INTEGER NOT NULL,
    dia       TEXT NOT NULL,
    caudas    INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, user_id, dia)
);
CREATE TABLE aventura_perfil (
    guild_id         INTEGER NOT NULL,
    user_id          INTEGER NOT NULL,
    partidas         INTEGER NOT NULL DEFAULT 0,
    vitorias         INTEGER NOT NULL DEFAULT 0,
    mortes           INTEGER NOT NULL DEFAULT 0,
    extracoes        INTEGER NOT NULL DEFAULT 0,
    melhor_salas     INTEGER NOT NULL DEFAULT 0,
    maior_acumulado  INTEGER NOT NULL DEFAULT 0,
    inimigos_total   INTEGER NOT NULL DEFAULT 0,
    tesouros_total   INTEGER NOT NULL DEFAULT 0,
    tempo_total_s    INTEGER NOT NULL DEFAULT 0,
    melhor_tempo_s   INTEGER NOT NULL DEFAULT 0,
    caudas_total     INTEGER NOT NULL DEFAULT 0,
    conquistas       TEXT NOT NULL DEFAULT '[]',
    PRIMARY KEY (guild_id, user_id)
);
""",
))

MIGRACOES.append((
    67,
    """
-- THE THREE CROWNS: tempo acumulado por dimensão (overworld, nether, end) desde o lançamento; o rei é quem tem mais em cada uma
CREATE TABLE reis_tempo (
    guild_id   INTEGER NOT NULL,
    dimensao   TEXT    NOT NULL,
    nome_norm  TEXT    NOT NULL,
    nome       TEXT    NOT NULL,
    segundos   INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, dimensao, nome_norm)
);
CREATE INDEX idx_reis_tempo_topo ON reis_tempo (guild_id, dimensao, segundos DESC);
""",
))

MIGRACOES.append((
    68,
    """
-- THE THREE CROWNS (motor): desempate por quem chegou primeiro ao tempo, rei atual, histórico de reinados, roubos de tempo e skins enviadas
ALTER TABLE reis_tempo ADD COLUMN atualizado INTEGER NOT NULL DEFAULT 0;
CREATE TABLE reis_estado (
    guild_id    INTEGER NOT NULL,
    dimensao    TEXT    NOT NULL,
    nome_norm   TEXT    NOT NULL,
    nome        TEXT    NOT NULL,
    coroado_em  INTEGER NOT NULL,
    maximo_s    INTEGER NOT NULL DEFAULT 0,   -- maior tempo dimensional que ele teve durante este reinado
    PRIMARY KEY (guild_id, dimensao)
);
CREATE TABLE reis_historico (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id    INTEGER NOT NULL,
    dimensao    TEXT    NOT NULL,
    nome_norm   TEXT    NOT NULL,
    nome        TEXT    NOT NULL,
    coroado_em  INTEGER NOT NULL,
    fim         INTEGER NOT NULL,
    duracao_s   INTEGER NOT NULL,
    maximo_s    INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX idx_reis_historico ON reis_historico (guild_id, fim DESC);
CREATE TABLE reis_roubos (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id      INTEGER NOT NULL,
    em            INTEGER NOT NULL,
    dimensao      TEXT    NOT NULL,
    matador_norm  TEXT    NOT NULL,
    matador       TEXT    NOT NULL,
    vitima_norm   TEXT    NOT NULL,
    vitima        TEXT    NOT NULL,
    segundos      INTEGER NOT NULL
);
CREATE INDEX idx_reis_roubos_par ON reis_roubos (guild_id, matador_norm, vitima_norm, em);
CREATE TABLE reis_skins (
    guild_id     INTEGER NOT NULL,
    nome_norm    TEXT    NOT NULL,
    nome         TEXT    NOT NULL,
    png          BLOB    NOT NULL,
    user_id      INTEGER NOT NULL DEFAULT 0,
    enviado_em   INTEGER NOT NULL,
    PRIMARY KEY (guild_id, nome_norm)
);
""",
))
MIGRACOES.append((
    69,
    """
CREATE TABLE criadores_videos (
    guild_id    INTEGER NOT NULL,
    chave       TEXT    NOT NULL,   -- identidade do link (sem rastreio): o mesmo vídeo não entra duas vezes
    user_id     INTEGER NOT NULL,
    plataforma  TEXT    NOT NULL,
    url         TEXT    NOT NULL,
    titulo      TEXT    NOT NULL DEFAULT '',
    baixado     INTEGER NOT NULL DEFAULT 0,
    criado_em   INTEGER NOT NULL,
    PRIMARY KEY (guild_id, chave)
);
CREATE INDEX idx_criadores_user ON criadores_videos (guild_id, user_id, criado_em DESC);
""",
))
MIGRACOES.append((
    70,
    """
-- Aula de humanidade da Kiza: o professor (dono) treina o jeito de conversar no privado; tudo fica salvo aqui
CREATE TABLE aula_cenas (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    professor   INTEGER NOT NULL,
    categoria   TEXT    NOT NULL,
    titulo      TEXT    NOT NULL DEFAULT '',
    situacao    TEXT    NOT NULL,
    quem        TEXT    NOT NULL DEFAULT 'Uma pessoa',
    origem      TEXT    NOT NULL DEFAULT 'base',   -- base | ia | manual
    criada_em   INTEGER NOT NULL,
    fim         INTEGER                            -- NULL = cena em andamento
);
CREATE INDEX idx_aula_cenas_prof ON aula_cenas (professor, id DESC);
CREATE TABLE aula_turnos (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    cena_id     INTEGER NOT NULL,
    ordem       INTEGER NOT NULL,                  -- a mesma fala da pessoa pode ter várias tentativas (mesma ordem)
    categoria   TEXT    NOT NULL,
    pessoa      TEXT    NOT NULL,                  -- o que a outra pessoa disse
    kiza        TEXT    NOT NULL,                  -- o que a Kiza respondeu (balões separados por quebra de linha)
    mensagem_id INTEGER NOT NULL DEFAULT 0,        -- mensagem do Discord com os botões
    veredito    TEXT,                              -- boa | editada | corrigida | dica | refeita | NULL (sem avaliar)
    criado_em   INTEGER NOT NULL
);
CREATE INDEX idx_aula_turnos_cena ON aula_turnos (cena_id, ordem, id);
CREATE INDEX idx_aula_turnos_msg ON aula_turnos (mensagem_id);
CREATE TABLE aula_licoes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo        TEXT    NOT NULL,                  -- dica (regra geral) | exemplo (resposta boa) | correcao (errado -> certo)
    categoria   TEXT    NOT NULL DEFAULT '',
    contexto    TEXT    NOT NULL DEFAULT '',       -- o que a pessoa disse / a situação
    ruim        TEXT    NOT NULL DEFAULT '',       -- o que a Kiza tinha dito (correcao)
    boa         TEXT    NOT NULL DEFAULT '',       -- como deveria ser
    texto       TEXT    NOT NULL DEFAULT '',       -- a regra ou o motivo, nas palavras do professor
    criada_em   INTEGER NOT NULL,
    ativa       INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX idx_aula_licoes_ativa ON aula_licoes (ativa, id DESC);
CREATE TABLE aula_provas (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    em          INTEGER NOT NULL,
    total       INTEGER NOT NULL,
    seguiu      INTEGER NOT NULL,                  -- aplicou o que foi ensinado numa situação NOVA
    errou       INTEGER NOT NULL,                  -- repetiu o erro ou ignorou a lição
    sem_juiz    INTEGER NOT NULL DEFAULT 0         -- não deu para julgar (sem cérebro na hora)
);
""",
))
