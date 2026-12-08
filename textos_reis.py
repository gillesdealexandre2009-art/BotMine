"""Textos do THE THREE CROWNS (Monarquia Dimensional): Discord e jogo. Mexa aqui para mudar qualquer frase.

No jogo NÃO usar o caractere de coroa nem outros símbolos Unicode (o Minecraft não os desenha): só texto e códigos de cor (§).
"""
from __future__ import annotations

# dimensão -> (nome, emoji do Discord, nome da coroa, cor do cargo/embed, nome do cargo, nome no jogo com cor)
DIMENSOES = {
    "overworld": ("Overworld", "🌿", "Verdant Regalia", 0x20C978, "Rei do Overworld", "§aOverworld"),
    "nether": ("Nether", "🔥", "Infernal Sovereign", 0xD82935, "Rei do Nether", "§cNether"),
    "end": ("The End", "🌌", "Void Emperor", 0x9661E8, "Rei do End", "§dThe End"),
}
DESCRICAO_CARGO = {
    "overworld": "Soberano do Overworld: mais tempo acumulado nas florestas e planícies do VULPUS.",
    "nether": "Soberano do Nether: mais tempo acumulado nas profundezas infernais do VULPUS.",
    "end": "Soberano do End: mais tempo acumulado no vazio do VULPUS.",
}

ANUNCIO_TITULO = "👑 UMA NOVA ERA COMEÇA!"
ANUNCIO = {
    "overworld": "O trono do **Overworld** agora pertence a **{nome}**.\nQue as florestas lembrem o seu reinado.",
    "nether": "O trono do **Nether** agora pertence a **{nome}**.\nQue o fogo do abismo lembre o seu reinado.",
    "end": "O trono do **The End** agora pertence a **{nome}**.\nQue o vazio guarde o seu nome.",
}
ANUNCIO_PRIMEIRO = "O trono do **{dim}** ganhou o seu primeiro soberano: **{nome}**.\nQue seu reinado seja lembrado."
ANUNCIO_ANTIGO = "Reinado anterior: **{antigo}**."
ROUBO_DISCORD = "⚔️ **{matador}** derrotou o rei **{vitima}** e roubou metade do tempo dele no **{dim}**: **+{tempo}**!"

# Mensagens enviadas ao chat do jogo
JOGO_ANUNCIO = "§6§lUMA NOVA ERA COMECA! §r§7O trono do {dim} §7agora pertence a §f§l{nome}§r§7. Que seu reinado seja lembrado."
JOGO_ANUNCIO_PRIMEIRO = "§6§lUM NOVO TRONO! §r§7O trono do {dim} §7ganhou o seu primeiro soberano: §f§l{nome}§r§7."
JOGO_ROUBO = "§e§lA COROA MUDOU DE MAOS! §r§f{matador} §7derrotou o rei §f{vitima} §7e roubou metade do tempo dele no {dim} §a(+{tempo})§7."

# /reis
TITULO_TRONOS = "👑 THE THREE CROWNS"
SUBTITULO = "Three dimensions. Three rulers. One world."
REGRA = "**Como virar rei:** quem acumula mais tempo em uma dimensão (desde o lançamento) é o rei dela.\n**Mate um rei e roube metade do tempo dele**: vale em qualquer lugar, mas a morte tem que ser feita por outro jogador que não seja do time dele (o mesmo par só pode repetir depois de 6 horas)."
TRONO_VAZIO = "*O trono está vazio. Quem será o primeiro soberano?*"
SEM_TEMPO = "Você ainda não acumulou tempo em nenhuma dimensão (conta só o tempo ativo: AFK não vale)."
SISTEMA_DESLIGADO = "O sistema THE THREE CROWNS está desligado no momento."
HISTORICO_VAZIO = "*Nenhum reinado encerrado ainda.*"
SINCRONIZADO = "✅ Cargos e coroas conferidos. {trocas}"
SEM_VINCULO = "🦊 Para enviar a skin, ligue sua conta do Minecraft primeiro com `/minecraft vincular`. A skin fica ligada ao seu nick."

# /skin
SKIN_ENVIADA = "✅ Skin de **{nome}** recebida! Ela aparece no site e nas vitrines dos reis (se você for rei, ela é a sua cara na exposição)."
SKIN_ERRO_ARQUIVO = "🦊 Mande um arquivo **PNG de skin do Minecraft** (64x64, ou 64x32 das antigas), com até 200 KB."
SKIN_REMOVIDA = "🗑️ Sua skin foi removida."
SKIN_NAO_TEM = "Você ainda não enviou uma skin."
SKIN_COMO_PEGAR = "No Minecraft Bedrock: Perfil › Editar personagem › Skins › Exportar, ou use um site de skins e baixe o PNG."
