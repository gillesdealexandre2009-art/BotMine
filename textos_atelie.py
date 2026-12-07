"""Textos do Ateliê da Toca (painel de personalização: cores, medalhas e cargo pessoal)."""

PAINEL_TITULO = "🎨 Ateliê da Toca"
PAINEL_DESCRICAO = (
    "Aqui o seu jeito aparece no servidor. Tudo é **só visual**: nada daqui muda permissão.\n\n"
    "🎨 **Cor do nome:** escolha nos menus logo abaixo.\n"
    "🏅 **Medalhas:** você ganhou várias? Escolha **quais exibir** (esconder não perde a medalha).\n"
    "🏷️ **Tag da Toca:** use a tag do servidor ao lado do seu nome e ganhe cargo e presente.\n"
    "🪪 **Meu perfil:** monte o cartão do seu `/perfil`: frase, cor do nome, cena de fundo e tom da madeira, com **prévia ao vivo**.\n"
    "🦊 **Meu cargo:** quem é **Apoiador**, **Kitsune** ou **Booster** cria o próprio cargo, com nome e cor. "
    "Kitsune e Booster ainda escolhem ícone e degradê; o Booster ganha cor holográfica."
)
PAINEL_RODAPE = "Cargos da equipe sempre aparecem por cima, para você saber quem é quem."
BOTAO_MEDALHAS = "Minhas medalhas"
BOTAO_CARGO = "Meu cargo"

SO_MEMBROS = "Para usar o Ateliê, primeiro conclua a verificação e vire Membro."
SEM_BENEFICIO = (
    "🦊 O cargo pessoal é para quem apoia a Toca: **Apoiador** (PIX), **Kitsune** ou **Booster** (impulso no Discord).\n"
    "Quando virar um deles, volte aqui e crie o seu. As **cores de nome** e as **medalhas** já são de todo mundo."
)

# ------------------------------------------------------------------ medalhas
MEDALHAS_NENHUMA = "🏅 Você ainda não tem medalhas. Elas vêm de eventos, testes e conquistas do servidor."
MEDALHAS_TITULO = "🏅 Minhas medalhas"
MEDALHAS_EXPLICA = "Marque as que quer **exibir**. As desmarcadas ficam guardadas: você pode voltar aqui e exibir de novo quando quiser."
MEDALHAS_PLACEHOLDER = "Escolha quais medalhas exibir"
MEDALHAS_SALVO = "🏅 Pronto! Exibindo: {lista}."
MEDALHAS_SALVO_NENHUMA = "🏅 Pronto! Nenhuma medalha à mostra (todas continuam guardadas)."
MEDALHAS_ERRO_PERM = "Não consegui mexer na medalha **{cargo}** agora (ela está acima de mim na lista de cargos). Avise a equipe."

# ------------------------------------------------------------------ cargo pessoal
CARGO_TITULO = "🦊 Meu cargo"
CARGO_TIPOS = {"apoiador": "💖 Apoiador", "kitsune": "🦊 Kitsune", "booster": "💎 Booster"}
CARGO_RECURSOS = {
    "apoiador": "nome e cor",
    "kitsune": "nome, cor, degradê e ícone",
    "booster": "nome, cor, degradê, holográfico e ícone",
}
CARGO_SEM_CARGO = "Você ainda não criou o seu. Toque em **Nome e cor** para começar."
CARGO_REGRAS = (
    "Regras: nome de 2 a 20 letras, sem links, menções nem se passar pela equipe. Cores muito escuras são clareadas para o nome continuar legível. "
    "O cargo é só visual e some se você deixar de ser Apoiador, Kitsune ou Booster."
)
BOTAO_NOME_COR = "Nome e cor"
BOTAO_HOLO = "Holográfico"
BOTAO_REMOVER = "Remover meu cargo"
PALETA_PLACEHOLDER = "Escolha uma cor pronta"
ICONE_PLACEHOLDER = "Escolha um ícone"
ICONE_NENHUM = "Sem ícone"
MODAL_TITULO = "Nome e cor do seu cargo"
MODAL_NOME = "Nome (2 a 20 letras)"
MODAL_COR = "Cor (#E8893A ou nome: âmbar, lago, musgo...)"
MODAL_COR2 = "Segunda cor do degradê (opcional)"

NOME_INVALIDO_TAMANHO = "O nome precisa ter de 2 a 20 letras."
NOME_INVALIDO_PROIBIDO = "Esse nome lembra a equipe ou o servidor. Escolha outro."
NOME_INVALIDO_REPETIDO = "Já existe um cargo com esse nome. Escolha outro."
COR_INVALIDA = "Não entendi a cor **{cor}**. Use um código como `#E8893A` ou o nome de uma cor da paleta."
SEM_DEGRADE = "O degradê é do **Kitsune** e do **Booster**."
SEM_ICONE = "O ícone é do **Kitsune** e do **Booster**."
SEM_HOLO = "A cor holográfica é só do **Booster**."
SEM_RECURSO_SERVIDOR = "Este servidor ainda não liberou cores avançadas (degradê e holográfico)."
SEM_ANCORA = "Não achei onde colocar o cargo na lista (falta o separador ✦ CORES ✦). Avise a equipe."
LIMITE_CARGOS = "O Ateliê chegou ao limite de cargos pessoais por enquanto. Avise a equipe."
ERRO_CRIAR = "Não consegui criar o seu cargo agora. Tente de novo em instantes; se repetir, avise a equipe."
CARGO_SALVO = "✅ Seu cargo está assim: {resumo}"
CARGO_REMOVIDO = "🗑️ Seu cargo pessoal foi removido. Você pode criar outro quando quiser."
CARGO_PERDIDO_LOG = "Cargo pessoal removido: a pessoa deixou de ser {tipo}."

# ------------------------------------------------------------------ admin
PUBLICADO = "✅ Ateliê publicado em {canal}."
SEM_CANAL = "Não achei o canal 🅾・atelie nem o canal de cargos. Use /setup para escolher o canal do painel de cargos."
DEGRADE_PLACEHOLDER = "Degradê pronto (Kitsune e Booster)"
BOTAO_APLICAR = "Aplicar"
PREVIA_EXPLICA = "👀 **Prévia (ainda não aplicada):** é assim que o seu nome vai ficar no tema escuro e no claro. Escolha à vontade e, quando gostar, toque em **Aplicar**."

# ------------------------------------------------------------------ meu perfil (cartão do /perfil)
BOTAO_PERFIL = "Meu perfil"
PERFIL_TITULO = "🪪 Meu perfil"
PERFIL_EXPLICA = "Assim está o seu cartão do `/perfil` agora. Cada mudança é salva na hora e a imagem abaixo se atualiza."
PERFIL_BOTAO_FRASE = "Minha frase"
PERFIL_BOTAO_INSTA = "Instagram"
PERFIL_BOTAO_JOGO = "Tempo de jogo"
PERFIL_BOTAO_PADRAO = "Voltar ao padrão"
PERFIL_COR_PLACEHOLDER = "Cor do seu nome no cartão"
PERFIL_CENA_PLACEHOLDER = "Cena de fundo do cartão"
PERFIL_TOM_PLACEHOLDER = "Tom da madeira do cartão"
PERFIL_MODAL = "Sua frase no cartão"
PERFIL_CAMPO_FRASE = "Frase (até 100 letras, sem links nem menções; vazio apaga)"
PERFIL_FRASE_VAZIA = "Depois de tirar links e menções não sobrou nada. Escreva uma frase só com texto."
PERFIL_INSTA_SEM = "📷 Você ainda não tem um Instagram aprovado pela equipe. Quando tiver, este botão mostra ou esconde ele no cartão."
PERFIL_ERRO_CARTAO = "Não consegui desenhar o cartão agora. Suas escolhas foram salvas; tente de novo em instantes."
PERFIL_COR_PADRAO = "Padrão (creme)"
