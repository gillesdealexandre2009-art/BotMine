"""Mensagens PRÉ-DEFINIDAS do sistema de parcerias da Kiza.

Nada aqui passa por IA: o sistema de parcerias não gasta nenhum token. Cada mensagem tem um IDENTIFICADOR (WELCOME, REQUIREMENTS, ...) e
uma lista de variações; o código escolhe uma sem repetir as últimas usadas. Os {campos} são preenchidos pelo código, e só entram fatos que
o sistema sabe (nome do servidor, modalidade, convite, datas). Para mudar a voz, edite este arquivo (ele é versionado) ou aponte a variável
de ambiente PARCERIAS_TEXTOS para um JSON {"ID": ["variação 1", "variação 2"]} que substitui os ids que quiser, sem mexer no código.

Campos disponíveis (quando fazem sentido): {servidor} {responsavel} {modalidade} {convite} {aprovado_em} {descricao} {vulpus} {site}
{codigo} {dias} {horas} {motivo} {mes} {entradas} {canal} {comando}
"""
from __future__ import annotations

import json
import logging
import os
import random
from typing import Optional

log = logging.getLogger("kiza.parcerias.textos")

NOME_MODALIDADE = {"normal": "Parceria", "mega": "Mega Parceria"}

# Fatos fixos da VULPUS que podem aparecer nas divulgações (vêm do config e da base de conhecimento; nada inventado).
VULPUS_APRESENTACAO = "Servidor de Minecraft Bedrock do Brasil, com comunidade no Discord, site próprio e a regra de que ninguém compra vantagem."

SERVIDOR_NAO_PERMITIDO = (
    "🦊 Aqui eu só atendo parceria. Se a equipe da VULPUS te passou um código, use `/parceria vincular`; "
    "sem código eu saio daqui sozinha em algumas horas."
)

# ============================================================================ catálogo (id -> variações)
CATALOGO: dict[str, list[str]] = {
    # Quando a Kiza chega a um servidor (e a pessoa ainda não vinculou)
    "WELCOME": [
        "Oi! Eu sou a Kiza, da comunidade VULPUS. Este servidor acabou de ser vinculado a um pedido de parceria. "
        "Eu só falo neste canal e só para assuntos da parceria.",
        "Olá, Kiza da VULPUS por aqui. O vínculo deu certo e a equipe da VULPUS vai analisar o pedido. "
        "Daqui para frente eu uso este canal só para avisos da parceria.",
    ],
    # O que a VULPUS pede
    "REQUIREMENTS": [
        "**Parceria**: pelo menos {normal_membros} membros e {normal_dias} dias de servidor.\n"
        "**Mega Parceria**: pelo menos {mega_membros} membros, {mega_dias} dias de servidor e uma equipe ativa.\n"
        "Nas duas: convite permanente, conteúdo em português (Brasil) e nada de conteúdo adulto, golpe, ódio ou raid. "
        "A pontuação ajuda a equipe a decidir, mas quem aprova é sempre uma pessoa.",
    ],
    # Check-in que o admin do servidor parceiro confirma no /parceria vincular
    "CHECKIN": [
        "Antes de enviar, confirme três coisas: o servidor é em português (Brasil), não tem conteúdo adulto, golpe, ódio nem raid, "
        "e (para Mega Parceria) a equipe está ativa. A equipe da VULPUS confere tudo antes de aprovar.",
    ],
    # Pedido entrou em análise
    "PARTNERSHIP_PENDING": [
        "Recebi o pedido do **{servidor}**. Agora a equipe da VULPUS analisa e responde por aqui. Pontuação do checklist: **{pontuacao}%**.",
        "Pedido do **{servidor}** registrado. A equipe da VULPUS vai olhar com calma; o checklist deu **{pontuacao}%**. Eu aviso neste canal assim que tiver resposta.",
    ],
    "PARTNERSHIP_APPROVED": [
        "Parceria aprovada! **{servidor}** agora é parceiro da VULPUS ({modalidade}), desde {aprovado_em}. Obrigada pela confiança.",
        "Deu certo: **{servidor}** e VULPUS são parceiros oficiais ({modalidade}) desde {aprovado_em}.",
    ],
    "PARTNERSHIP_REJECTED": [
        "A equipe da VULPUS analisou o pedido do **{servidor}** e, por enquanto, não vai seguir com a parceria.{motivo} "
        "Dá para tentar de novo mais para frente.",
        "O pedido do **{servidor}** não foi aprovado agora.{motivo} Obrigada pelo interesse, e a porta continua aberta.",
    ],
    # Apresentação oficial: a equipe parceira copia/posta para divulgar a VULPUS
    "NORMAL_PARTNERSHIP": [
        "**Parceria com a VULPUS**\n"
        "{vulpus}\n\n"
        "Convite: {convite}\n"
        "Site: {site}\n\n"
        "Pode copiar este texto e divulgar no {servidor}. Quando quiser trocar algo, é só chamar a equipe da VULPUS.",
    ],
    # Explica a Mega Parceria ao aprovar
    "MEGA_PARTNERSHIP": [
        "Esta é uma **Mega Parceria**: de vez em quando eu divulgo a VULPUS aqui e o **{servidor}** na VULPUS, sempre nos canais combinados, "
        "e o servidor ganha uma página no site. A cada mês mando um resumo de quantas pessoas entraram pela parceria (só números).",
    ],
    "PARTNERSHIP_PAUSED": [
        "A parceria com **{servidor}** foi pausada.{motivo} Enquanto estiver pausada, eu não divulgo nada.",
        "Pausei a parceria com **{servidor}**.{motivo} Sem divulgação até a equipe reativar.",
    ],
    "PARTNERSHIP_RESUMED": [
        "A parceria com **{servidor}** voltou ao normal. Obrigada por resolver!",
        "Reativei a parceria com **{servidor}**. Está tudo certo para as próximas divulgações.",
    ],
    "PARTNERSHIP_EXPIRED": [
        "O pedido de parceria de **{servidor}** expirou porque o código de vínculo venceu sem ser usado. A equipe pode gerar outro código.",
    ],
    "PARTNERSHIP_REMOVED": [
        "A parceria com **{servidor}** foi encerrada.{motivo} Obrigada por todo esse tempo juntos.",
        "Encerramos a parceria com **{servidor}**.{motivo} Valeu pela companhia.",
    ],
    # Divulgação da VULPUS no servidor parceiro (6 variações)
    "VULPUS_ADVERTISEMENT": [
        "Conheça a **VULPUS**, nossa parceira: {vulpus}\nEntre pela toca: {convite}",
        "Parceria boa a gente divulga. **VULPUS**: {vulpus}\nConvite: {convite}",
        "Dica de servidor parceiro: **VULPUS**. {vulpus}\nSe quiser conhecer: {convite}",
        "Quem curte Minecraft Bedrock tem que passar na **VULPUS**. {vulpus}\nÉ só entrar por aqui: {convite}",
        "Lembrete amigo: a **VULPUS** é parceira deste servidor. {vulpus}\nConvite: {convite}",
        "Vem conhecer a **VULPUS**! {vulpus}\nO convite está aqui: {convite}",
    ],
    # Divulgação do parceiro na VULPUS (6 variações)
    "PARTNER_ADVERTISEMENT": [
        "Conheça o **{servidor}**, parceiro da VULPUS desde {aprovado_em}.\n{descricao}\nConvite: {convite}",
        "Parceiro da casa: **{servidor}**.\n{descricao}\nPara entrar: {convite}",
        "Hoje o destaque é o **{servidor}**, parceiro da VULPUS.\n{descricao}\nConvite: {convite}",
        "Você já conhece o **{servidor}**? É parceiro da VULPUS desde {aprovado_em}.\n{descricao}\nConvite: {convite}",
        "Passa lá no **{servidor}**, parceiro nosso!\n{descricao}\nO convite: {convite}",
        "Mais um parceiro para conhecer: **{servidor}**.\n{descricao}\nEntre por aqui: {convite}",
    ],
    # Avisos operacionais (equipe e parceiro)
    "CONTRATO_CANAIS": [
        "**Os dois canais da Kiza no seu servidor**\n"
        "• **Canal de parcerias** (cartões): a Kiza posta o cartão da VULPUS e renova o dele de tempos em tempos, apagando só a mensagem antiga dela. Precisa de: Ver Canal, Enviar Mensagens e Incorporar Links.\n"
        "• **Canal da Kiza** (conversa, opcional): onde ela responde quando é chamada e, se você ligar no painel, solta as perguntas do dia. Fora dele ela só responde se for mencionada.\n"
        "A Kiza nunca apaga mensagens de pessoas, nunca cria nem apaga canais ou cargos e nada vem ligado sozinho: tudo está no Painel da Kiza ({painel}).",
    ],
    "AVISO_PARCEIROS_V2": [
        "🦊 **Novidades da Kiza para parceiros**\n"
        "Agora existem dois canais por servidor: o **canal de parcerias** (onde ficam os cartões) e, opcionalmente, o **canal da Kiza** (conversa). Dá para ter o cartão da VULPUS também aqui, renovado junto com o de vocês.\n"
        "**Nada muda sozinho:** tudo vem desligado até alguém com Gerenciar Servidor ligar no Painel da Kiza ({painel}). O combinado do canal de parcerias continua o mesmo: ele precisa ter gente conversando.",
    ],
    "PARCERIA_ATIVA_DM": [
        "🎉 **Parceria ativa!** **{servidor}** agora é parceiro da VULPUS ({modalidade}).\n\n"
        "Ficou assim: o cartão da VULPUS aparece em {canal_deles}; o seu aparece em {canal_vulpus}.{linha_mega} Está tudo funcionando nos conformes.\n\n"
        "Um combinado importante: a parceria só vale se esse canal for usado de verdade, com gente conversando. Colocar o cartão num lugar parado ou escondido só para constar "
        "é uso indevido, e a equipe pode pausar ou encerrar a parceria. Eu confiro de tempos em tempos, e **só conto mensagens: não leio nem guardo o que as pessoas escrevem**.\n\n"
        "Você acompanha tudo, renova o cartão e pede um envio imediato pelo Portal do parceiro: {portal}\n"
        "As outras funções da Kiza no seu servidor só entram se você ligar: nada vem ligado sozinho. Qualquer dúvida, chame a equipe da VULPUS. 🦊",
    ],
    "PARCERIA_SEM_MOVIMENTO_DM": [
        "🦊 Oi! Conferi o canal onde o cartão da parceria com **{servidor}** aparece e vi pouco movimento: {resumo} nos últimos {dias} dias (só contei, não li nada).\n"
        "A parceria só vale com o canal vivo, com gente conversando. Você tem **{prazo} dias** para movimentar o canal ou mudar o cartão de lugar (Portal do parceiro). "
        "Passado o prazo sem mudança, a equipe pode pausar a parceria. Se foi um mês parado por motivo bom, é só avisar a equipe.",
    ],
    "DESTINO_PAUSADO": [
        "Não consegui divulgar em {canal} ({motivo}). Pausei só esse destino; a parceria continua. Quando o canal estiver certo, rode `{comando}`.",
    ],
    "RELATORIO_MENSAL": [
        "**Relatório de {mes}**: {entradas} pessoa(s) entraram pelo convite da parceria **{servidor}**. Só contagem, sem dados de ninguém. Obrigada!",
        "Resumo de {mes}: **{entradas}** entrada(s) pela parceria com **{servidor}**. Seguimos juntos!",
    ],
    "REVISAO_FALHOU": [
        "A revisão automática da parceria com **{servidor}** encontrou um problema: {motivo}. Pausei a parceria até a equipe conferir.",
    ],
    # Mensagem pronta que a equipe copia e cola para um servidor que quer procurar (a Kiza NUNCA envia isso sozinha)
    "CONVITE_PROSPECTO": [
        "Oi, tudo bem? Aqui é da equipe da VULPUS. {vulpus}\n\n"
        "Gostamos do **{nome}** e queremos propor uma parceria, sem pressão nenhuma. Temos dois formatos:\n"
        "- **Parceria**: registro do servidor, mensagem oficial de apresentação e cada lado divulga por conta própria.\n"
        "- **Mega Parceria**: a Kiza divulga os dois servidores de vez em quando, com página no nosso site e resumo mensal de entradas.\n\n"
        "{requisitos}\n\n"
        "Se topar, é só seguir: 1) convide a Kiza: {link_kiza}\n2) quem tem **Gerenciar Servidor** roda `/parceria vincular` com o código "
        "`{codigo}` (vale por {dias} dias, uso único).\nMais detalhes: {site_parceiro}",
        "Olá! Somos da VULPUS. {vulpus}\n\n"
        "Vimos o **{nome}** e achamos que uma parceria pode ser boa para os dois. Sem compromisso: se não fizer sentido agora, tudo bem.\n\n"
        "{requisitos}\n\n"
        "Funciona assim: a Kiza (nossa representante) entra no servidor pelo link {link_kiza} e o admin usa `/parceria vincular` com o código "
        "`{codigo}` (uso único, vale por {dias} dias). A nossa equipe analisa e responde. As duas modalidades, Parceria e Mega Parceria, estão explicadas em {site_parceiro}",
        "Oi! Aqui é a equipe da VULPUS. {vulpus}\n\n"
        "Queremos conversar com o **{nome}** sobre uma parceria. Pode ser a Parceria simples (apresentação oficial e registro) ou a Mega Parceria "
        "(divulgação recíproca ocasional, página no site e relatório mensal). Quem decide o que combina mais é você.\n\n"
        "{requisitos}\n\n"
        "Para começar: convide a Kiza em {link_kiza} e rode `/parceria vincular` com o código `{codigo}` (uso único, {dias} dias de validade). "
        "Página com tudo: {site_parceiro}",
    ],
    # Painéis do /setup (os números dos requisitos vêm do config.AJUSTES na hora de publicar)
    "PAINEL_PARCERIAS_TITULO": ["🤝 Parceiros da VULPUS"],
    "PAINEL_PARCERIAS_DESC": [
        "Comunidades que caminham com a gente.\n\n"
        "**Parceria**: registro do servidor e mensagem oficial de apresentação; cada lado divulga por conta própria, sem divulgação recorrente da Kiza "
        "(a Kiza só fica no servidor parceiro se ele quiser).\n"
        "**Mega Parceria**: a Kiza divulga os dois servidores de vez em quando, o parceiro ganha página no site, convite próprio com resumo mensal de entradas e lugar no mural. "
        "Toda aprovação é feita por uma pessoa da equipe.\n\nQuer entrar? Use o painel **Pedir parceria**.",
    ],
    "PAINEL_PEDIR_TITULO": ["📨 Pedir parceria"],
    "PAINEL_PEDIR_DESC": [
        "Quer ser parceiro da VULPUS? É só clicar em **Pedir parceria** e preencher o formulário, ou abrir um ticket de Parceria para conversar com a equipe.\n\n"
        "**Como funciona**\n"
        "1. Você abre o pedido pelo botão.\n"
        "2. A equipe analisa e gera um código de uso único.\n"
        "3. Você convida a Kiza e usa o código com `/parceria vincular`.\n"
        "4. Uma pessoa da equipe aprova (a Kiza nunca aprova sozinha).\n"
        "5. Pronto: tudo ativo.",
    ],
    "PAINEL_REQUISITOS_TITULO": ["📋 Requisitos para parceria"],
    "PAINEL_REQUISITOS_DESC": [
        "**Parceria**: pelo menos **{normal_membros}** membros e **{normal_dias}** dias de servidor.\n"
        "**Mega Parceria**: pelo menos **{mega_membros}** membros, **{mega_dias}** dias de servidor e equipe ativa (só **{mega_max}** Mega Parcerias ao mesmo tempo).\n"
        "Nas duas: convite permanente e conteúdo em português (Brasil)."
    ],
    "PAINEL_REQUISITOS_INTRO": [
        "Parceria boa é troca justa entre comunidades. Aqui está o que você ganha, o que a gente pede, o que fica de fora e como o processo anda. "
        "A pontuação do checklist ajuda, mas **quem decide é uma pessoa da equipe**, nunca a Kiza.",
    ],
    "PAINEL_REQUISITOS_GANHA_NORMAL": [
        "• Seu servidor registrado como parceiro da VULPUS\n"
        "• Mensagem oficial de apresentação da VULPUS, pronta para a sua equipe divulgar\n"
        "• Cada comunidade divulga a outra por conta própria\n"
        "• A Kiza pode ficar no seu servidor, se vocês quiserem (sem divulgação recorrente)"
    ],
    "PAINEL_REQUISITOS_GANHA_MEGA": [
        "• Tudo da Parceria\n"
        "• A Kiza divulga o seu servidor na VULPUS, de vez em quando, e a VULPUS no seu\n"
        "• Página do seu servidor no nosso site\n"
        "• Convite próprio da VULPUS e resumo mensal de quantas pessoas entraram pela parceria\n"
        "• Seu servidor no mural de parceiros e cargo de Parceiro para quem responde por ele"
    ],
    "PAINEL_REQUISITOS_VETOS": [
        "Não fechamos parceria com servidor de **conteúdo adulto**, **golpe**, **discurso de ódio**, **raid**, ou que **não seja em português (Brasil)**."
    ],
    "PAINEL_REQUISITOS_ESPERAMOS": [
        "• Manter o convite permanente funcionando\n"
        "• Na Mega, deixar a Kiza divulgar só no canal que vocês escolheram\n"
        "• Avisar a equipe se o servidor mudar de rumo, de nome ou de dono\n"
        "• A cada 30 dias a Kiza confere se está tudo certo (convite válido, servidor ativo)"
    ],
    "PAINEL_REQUISITOS_PASSOS": [
        "**1.** Peça a parceria pelo painel **Pedir parceria**.\n"
        "**2.** A equipe analisa os requisitos.\n"
        "**3.** Você convida a Kiza para o seu servidor e confirma que responde por ele.\n"
        "**4.** Uma pessoa da equipe aprova.\n"
        "**5.** Tudo ativo."
    ],
    "PAINEL_REQUISITOS_DUVIDAS": [
        "• **Posso sair ou pausar?** Sim, quando quiser.\n"
        "• **A Kiza manda mensagem privada para alguém?** Não, nunca por conta própria.\n"
        "• **A Kiza usa IA para cuidar da parceria?** Não: são mensagens prontas e regras fixas.\n"
        "• **E se eu quiser virar Mega depois?** Pede a promoção e passa pela mesma análise."
    ],
    "PEDIDO_RECEBIDO": [
        "Pedido enviado! A equipe da VULPUS vai olhar e, se der certo, você recebe o código para vincular. Pode demorar um pouquinho, tudo bem?",
    ],
    "PEDIDO_DUPLICADO": [
        "Já existe um pedido ou parceria para esse servidor, então não precisa mandar de novo. Se quiser falar sobre ele, abra um ticket de Parceria.",
        "Esse servidor (ou esse convite) já está no nosso radar. Por isso não abri outro pedido. Qualquer dúvida, chame a equipe pelo ticket de Parceria.",
    ],
    "MURAL_TITULO": ["Parceiros da VULPUS"],
    "MURAL_VAZIO": ["Ainda não há parceiros ativos por aqui."],
    "SAIDA_PENDENTE": [
        "Fiquei {horas} horas sem receber um código de parceria, então estou saindo. Se foi engano, é só falar com a equipe da VULPUS.",
    ],
}

# ============================================================================ kit de apresentação (a equipe copia e cola)
KIT: dict[str, str] = {
    "convite": (
        "Oi, tudo bem? Aqui é da equipe da VULPUS, um servidor de Minecraft Bedrock do Brasil. "
        "Vimos o seu servidor e achamos que uma parceria podia ser boa para os dois lados. "
        "Se tiver interesse, é só responder por aqui que a gente combina tudo com calma."
    ),
    "requisitos": (
        "Os requisitos da VULPUS são simples: Parceria a partir de {normal_membros} membros e {normal_dias} dias de servidor; "
        "Mega Parceria a partir de {mega_membros} membros, {mega_dias} dias e equipe ativa. Nas duas: convite permanente, "
        "conteúdo em português (Brasil) e sem conteúdo adulto, golpe, ódio ou raid."
    ),
    "beneficios": (
        "Parceria: apresentação oficial da VULPUS para a sua equipe divulgar e registro do seu servidor como parceiro. "
        "Mega Parceria: divulgação recíproca ocasional (a Kiza divulga a VULPUS no seu servidor e o seu servidor na VULPUS), "
        "página no nosso site e um resumo mensal de quantas pessoas entraram pela parceria."
    ),
    "passos": (
        "Para fechar: 1) a gente te passa um código de uso único; 2) a sua equipe convida a Kiza para o servidor; "
        "3) quem tem a permissão Gerenciar Servidor roda `/parceria vincular` com o código; 4) a equipe da VULPUS analisa e aprova."
    ),
}


# ============================================================================ override opcional e renderização
class _Seguro(dict):
    def __missing__(self, chave: str) -> str:
        return ""


_override: Optional[dict[str, list[str]]] = None


def _carregar_override() -> dict[str, list[str]]:
    global _override
    if _override is None:
        _override = {}
        caminho = os.getenv("PARCERIAS_TEXTOS", "").strip()
        if caminho:
            try:
                with open(caminho, encoding="utf-8") as f:
                    bruto = json.load(f)
                _override = {
                    k: [str(v) for v in vs] for k, vs in bruto.items() if k in CATALOGO and isinstance(vs, list) and vs and all(isinstance(v, str) for v in vs)
                }
            except (OSError, ValueError):
                log.warning("PARCERIAS_TEXTOS inválido; usando os textos do arquivo", exc_info=True)
    return _override


def recarregar_override() -> None:
    global _override
    _override = None


def variacoes(identificador: str) -> list[str]:
    ov = _carregar_override()
    return ov.get(identificador) or CATALOGO[identificador]


def ids_das_variacoes(identificador: str) -> list[str]:
    return [f"{identificador}.{i}" for i in range(len(variacoes(identificador)))]


def renderizar(identificador: str, indice: int = 0, **campos: object) -> str:
    modelos = variacoes(identificador)
    modelo = modelos[indice % len(modelos)]
    campos.setdefault("vulpus", VULPUS_APRESENTACAO)
    return modelo.format_map(_Seguro({k: ("" if v is None else v) for k, v in campos.items()})).strip()


def escolher(identificador: str, ultimos: Optional[list[str]] = None, rng: Optional[random.Random] = None) -> tuple[str, int]:
    """Escolhe uma variação que NÃO esteja entre os ids usados por último (`ultimos`, ex.: os 3 últimos). Devolve (id_da_variacao, indice).
    Se houver poucas variações (todas recentes), cai para a menos recente."""
    rng = rng or random
    ids = ids_das_variacoes(identificador)
    ultimos = list(ultimos or [])
    livres = [i for i, vid in enumerate(ids) if vid not in ultimos]
    if not livres:
        # todas foram usadas recentemente: a que está há mais tempo na lista de últimos
        pos = {vid: ultimos.index(vid) for vid in ids if vid in ultimos}
        indice = min(range(len(ids)), key=lambda i: pos.get(ids[i], -1))
        return ids[indice], indice
    indice = rng.choice(livres)
    return ids[indice], indice


def texto(identificador: str, ultimos: Optional[list[str]] = None, rng: Optional[random.Random] = None, **campos: object) -> tuple[str, str]:
    """(id_da_variacao, texto pronto)."""
    vid, indice = escolher(identificador, ultimos, rng)
    return vid, renderizar(identificador, indice, **campos)


def motivo_texto(motivo: str) -> str:
    """Para os campos {motivo}: ' Motivo: ...' ou vazio."""
    motivo = (motivo or "").strip()
    return f" Motivo: {motivo}." if motivo and not motivo.endswith(".") else (f" Motivo: {motivo}" if motivo else "")
