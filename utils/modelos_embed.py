"""Modelos PRONTOS de mensagens e embeds do Painel da Kiza: o admin escolhe um, o editor abre preenchido e ele só ajusta. Texto direto, sem enfeite, com as variáveis do servidor.

Cada modelo é validado pelos mesmos limites do Discord (há teste que garante isso). `uso` diz onde combina: boas_vindas, saida, ou geral.
"""
from __future__ import annotations

from typing import Any


def _e(**kw: Any) -> dict[str, Any]:
    base = {"titulo": "", "titulo_url": "", "descricao": "", "cor": "#e5731c", "autor": {"nome": "", "url": "", "icone": ""}, "imagem": "", "thumbnail": "",
            "campos": [], "rodape": {"texto": "", "icone": ""}, "timestamp": False}
    base.update(kw)
    return base


def _c(nome: str, valor: str, lado: bool = False) -> dict[str, Any]:
    return {"nome": nome, "valor": valor, "lado_a_lado": lado}


MODELOS: tuple[dict[str, Any], ...] = (
    {"id": "boas_vindas_simples", "nome": "Boas-vindas simples", "categoria": "Entrada", "uso": "boas_vindas", "descricao": "Uma linha de boas-vindas, direta e discreta.",
     "conteudo": "Bem-vindo(a), {@user}! Você é o {user.position} membro de {guild.name}.", "embed": None},
    {"id": "boas_vindas_cartao", "nome": "Boas-vindas com cartão", "categoria": "Entrada", "uso": "boas_vindas", "descricao": "Cartão com a foto da pessoa, o total de membros e data de entrada.",
     "conteudo": "", "embed": _e(titulo="Bem-vindo(a), {user.name}", descricao="Você acaba de entrar em **{guild.name}**. Dê uma olhada nas regras e se apresente.", cor="#e5731c",
                                 thumbnail="{user.avatar}", campos=[_c("Membros", "{guild.size}", True), _c("Você é o", "{user.position}", True), _c("Conta criada em", "{user.created}", True)],
                                 rodape={"texto": "{guild.name}", "icone": "{guild.icon}"}, timestamp=True)},
    {"id": "boas_vindas_guia", "nome": "Boas-vindas com guia do servidor", "categoria": "Entrada", "uso": "boas_vindas", "descricao": "Entrada com os primeiros passos: regras, apresentação, anúncios e ajuda.",
     "conteudo": "{@user}", "embed": _e(titulo="Sua chegada foi registrada", descricao="Bem-vindo(a) a **{guild.name}**. Antes de começar, siga estes passos:\n\n**1.** Leia as regras.\n**2.** Escolha seus cargos.\n**3.** Apresente-se no canal de conversa.\n**4.** Veja os avisos para ficar por dentro das novidades.\n\nSe precisar de ajuda, chame a equipe.",
                                         cor="#5aa0e8", thumbnail="{guild.icon}", campos=[_c("Exploradores", "{guild.size}", True), _c("Entrou", "{user.joined}", True), _c("Conta", "{user.age}", True)],
                                         rodape={"texto": "Seja bem-vindo(a)", "icone": ""})},
    {"id": "saida_simples", "nome": "Despedida simples", "categoria": "Saída", "uso": "saida", "descricao": "Uma linha discreta quando alguém sai.",
     "conteudo": "{user.name} saiu de {guild.name}. Agora somos {guild.size}.", "embed": None},
    {"id": "saida_cartao", "nome": "Despedida com cartão", "categoria": "Saída", "uso": "saida", "descricao": "Cartão com o tempo que a pessoa ficou e o total de membros.",
     "conteudo": "", "embed": _e(titulo="{user.name} saiu", descricao="Até a próxima. A porta continua aberta.", cor="#8a8f98", thumbnail="{user.avatar}",
                                 campos=[_c("Entrou em", "{user.joined}", True), _c("Agora somos", "{guild.size}", True)], rodape={"texto": "{guild.name}", "icone": "{guild.icon}"}, timestamp=True)},
    {"id": "regras", "nome": "Regras do servidor", "categoria": "Informação", "uso": "geral", "descricao": "Lista de regras numeradas, pronta para editar.",
     "conteudo": "", "embed": _e(titulo="Regras de {guild.name}", descricao="Ao participar, você concorda com estas regras. A equipe pode aplicar punições a quem descumprir.", cor="#e5731c",
                                 campos=[_c("1. Respeito", "Trate todo mundo com educação. Sem ofensas, preconceito ou assédio."), _c("2. Sem spam", "Nada de flood, divulgação sem permissão ou mensagens repetidas."),
                                         _c("3. Conteúdo adequado", "Nada de conteúdo sexual, violento ou ilegal."), _c("4. Use os canais certos", "Cada assunto no seu canal."),
                                         _c("5. Siga a equipe", "As decisões da equipe valem. Em caso de dúvida, abra um ticket.")], rodape={"texto": "Última atualização: {date}", "icone": ""})},
    {"id": "anuncio", "nome": "Anúncio", "categoria": "Comunidade", "uso": "geral", "descricao": "Aviso geral com título, texto e rodapé.",
     "conteudo": "", "embed": _e(titulo="Anúncio", descricao="Escreva aqui o aviso para a comunidade.", cor="#5aa0e8", rodape={"texto": "Equipe de {guild.name}", "icone": "{guild.icon}"}, timestamp=True)},
    {"id": "novidades", "nome": "Novidades e atualização", "categoria": "Comunidade", "uso": "geral", "descricao": "Lista do que mudou, em tópicos.",
     "conteudo": "", "embed": _e(titulo="Novidades de {date}", descricao="O que mudou em {guild.name}:", cor="#52b37f",
                                 campos=[_c("Novo", "• Item 1\n• Item 2"), _c("Melhorias", "• Item 1"), _c("Correções", "• Item 1")], timestamp=True)},
    {"id": "evento", "nome": "Evento", "categoria": "Comunidade", "uso": "geral", "descricao": "Convite para um evento, com data, horário e local.",
     "conteudo": "", "embed": _e(titulo="Nome do evento", descricao="Descreva o que vai acontecer e como participar.", cor="#e0a93b",
                                 campos=[_c("Data", "dd/mm/aaaa", True), _c("Horário", "00:00 (Brasília)", True), _c("Onde", "#canal ou endereço do servidor", True), _c("Prêmios", "Descreva aqui")],
                                 rodape={"texto": "Participe!", "icone": ""})},
    {"id": "sorteio", "nome": "Sorteio", "categoria": "Comunidade", "uso": "geral", "descricao": "Divulgação de sorteio com prêmio e regras de participação.",
     "conteudo": "", "embed": _e(titulo="Sorteio: nome do prêmio", descricao="Reaja na mensagem para participar.", cor="#e5731c",
                                 campos=[_c("Prêmio", "Descreva o prêmio", True), _c("Termina em", "dd/mm/aaaa", True), _c("Como participar", "1. Reaja à mensagem.\n2. Esteja no servidor até o resultado.")])},
    {"id": "ajuda", "nome": "Central de ajuda", "categoria": "Suporte", "uso": "geral", "descricao": "Explica como pedir ajuda e onde achar respostas.",
     "conteudo": "", "embed": _e(titulo="Precisa de ajuda?", descricao="Veja primeiro as perguntas frequentes. Se não resolver, fale com a equipe.", cor="#5aa0e8",
                                 campos=[_c("Perguntas frequentes", "Canal de FAQ", True), _c("Falar com a equipe", "Abra um ticket", True), _c("Horário de atendimento", "Todos os dias, 9h às 22h", True)])},
    {"id": "links", "nome": "Links e redes", "categoria": "Informação", "uso": "geral", "descricao": "Lista de links oficiais da comunidade.",
     "conteudo": "", "embed": _e(titulo="Links oficiais", descricao="Onde encontrar {guild.name} fora do Discord.", cor="#8a8f98",
                                 campos=[_c("Site", "[Abrir](https://exemplo.com)", True), _c("Redes", "[Abrir](https://exemplo.com)", True), _c("Convite", "https://discord.gg/seu-convite")])},
    {"id": "cargos", "nome": "Escolha de cargos", "categoria": "Informação", "uso": "geral", "descricao": "Explica os cargos disponíveis e como pegar.",
     "conteudo": "", "embed": _e(titulo="Cargos de {guild.name}", descricao="Escolha os cargos que combinam com você.", cor="#9b6ae0",
                                 campos=[_c("Cargo 1", "Para quem...", True), _c("Cargo 2", "Para quem...", True), _c("Como pegar", "Descreva aqui como a pessoa pega o cargo")])},
    {"id": "aviso_importante", "nome": "Aviso importante", "categoria": "Comunidade", "uso": "geral", "descricao": "Aviso em destaque (cor vermelha).",
     "conteudo": "", "embed": _e(titulo="Aviso importante", descricao="Escreva aqui o que todo mundo precisa saber.", cor="#e46257", rodape={"texto": "Equipe de {guild.name}", "icone": ""}, timestamp=True)},
    {"id": "info_servidor", "nome": "Informações do servidor", "categoria": "Informação", "uso": "geral", "descricao": "Cartão com os números do servidor, atualizados na hora de enviar.",
     "conteudo": "", "embed": _e(titulo="{guild.name}", descricao="Um resumo da comunidade.", cor="#e5731c", thumbnail="{guild.icon}",
                                 campos=[_c("Membros", "{guild.size}", True), _c("Canais", "{guild.channels}", True), _c("Impulsos", "{guild.boosts}", True), _c("Dono", "{guild.owner}", True)])},
)


def listar() -> list[dict[str, Any]]:
    return [dict(m) for m in MODELOS]


def obter(modelo_id: str) -> dict[str, Any] | None:
    return next((dict(m) for m in MODELOS if m["id"] == modelo_id), None)
