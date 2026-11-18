# API do Portal do parceiro e das páginas personalizadas (contrato)

> **Implementado** em `site_api/portal.py` e `site_api/paginas.py` (lógica em `cogs/parcerias_portal.py`). Testes: `tests/test_portal_api.py`. Diferenças em relação ao rascunho inicial: o `GET /painel/api/parceiros/imagem/<id>` é público pelo id secreto (96 bits) para o `<img>` do portal mostrar a prévia sem cabeçalho; sessões de **visitante** (login do portal por quem não é membro da VULPUS) só chamam `/painel/api/parceiros/*`, `/painel/api/pagina/*` e `/painel/api/sair`; `GET /painel/api/pagina/minha` devolve também `slug_sugerido`; edições do cartão de parceiro ativo chegam à equipe pelos botões Aprovar/Recusar edição.

Contrato entre o **bot** (`site_api/`, implementa) e o **site** (`../SiteMine`, consome). Se o bot precisar mudar algo, atualize este arquivo e avise.
Base: a mesma origem da API que o site já usa (`https://botmine-production-70b0.up.railway.app`). Sessão: o mesmo token do login do Discord
(`localStorage.vulpus_sessao`, enviado como o site já faz nas outras chamadas autenticadas; veja `js/comum.js` e `site_api/comunidade.py`).
Todas as respostas são JSON, erros como `{"erro":"codigo","mensagem":"texto para o usuário"}` com o status HTTP certo (400/401/403/404/409/413/429).
Nada de dado privado em respostas públicas. Texto vindo do usuário NUNCA é HTML: o site usa `textContent`.

## 1. Portal do parceiro (precisa de sessão)

O usuário só enxerga servidores onde tem **Gerenciar Servidor** (o bot guarda a lista de servidores do OAuth `guilds` no login; o escopo `guilds`
precisa estar no login do site).

### GET `/painel/api/parceiros/portal`
```
{ "usuario": {"id":"123","nome":"Ana"},
  "convite_kiza": "https://discord.com/oauth2/authorize?...",
  "requisitos": {"normal":{"membros":50,"dias":14},"mega":{"membros":150,"dias":60},"teto_mega":20,"mega_ativas":3},
  "servidores": [
    {"guild_id":"456","nome":"Sonhe","icone":"https://cdn.discordapp.com/icons/...png"|null,"kiza_presente":false,
     "parceria": null | {"id":7,"status":"rascunho|em_analise|ativa|pausada|encerrada|recusada","modalidade":"normal|mega",
                         "modalidade_pedida":"normal|mega","mensagem_equipe":"texto|null","atualizado_em":1763000000}} ] }
```

### GET `/painel/api/parceiros/rascunho?guild_id=456`  /  PUT mesma rota (salva sozinho a cada etapa; idempotente)
Corpo do PUT (todos opcionais; o servidor valida o que veio e devolve o rascunho completo ou `{"erros":{"campo":"mensagem"}}` com 400):
```
{ "nome":"2..80", "convite":"https://discord.gg/xxxx (permanente, do MESMO servidor)", "modalidade_pedida":"normal|mega",
  "descricao":"até 300 (resumo do cartão)", "texto":"até 3500 (apresentação do post; markdown do Discord; sem menções)",
  "cor":"#RRGGBB", "banner_id":"id de imagem enviada|null", "logo_id":"...|null",
  "equipe_ativa":true|false, "sem_vetos":true|false, "etapa":1..5, "contato":"texto livre curto opcional" }
```
Resposta: o mesmo objeto + `"id"`, `"guild_id"`, `"atualizado_em"`, `"pronto_para_enviar":bool`, `"faltando":["campo",...]`.

### POST `/painel/api/parceiros/imagem?guild_id=456&tipo=banner|logo` (multipart, campo `arquivo`)
PNG/JPG/WebP até 3 MB (o bot valida de verdade com Pillow, reencoda e limita a 1600 px). Resposta `{"imagem_id":"abc","url":"/painel/api/parceiros/imagem/abc"}`.
GET `/painel/api/parceiros/imagem/<id>`: devolve a imagem; antes de aprovada só o dono do rascunho e a equipe veem; depois de aprovada é pública (cache longo).
DELETE na mesma rota remove.

### GET `/painel/api/parceiros/checagem?guild_id=456`
Confere ao vivo (membros, idade do servidor, verificação, convite válido e permanente, Kiza presente e com permissão no canal):
```
{ "kiza_presente":true,"convite_valido":true,"pontuacao":78,
  "itens":[{"id":"membros","rotulo":"Membros","ok":true|false|null,"detalhe":"135 de 50 pedidos"}, ...],
  "canais":[{"id":"1","nome":"geral","pode_enviar":true}]   // canais onde a Kiza pode divulgar
}
```
### POST `/painel/api/parceiros/canal`  `{"guild_id":"456","canal_id":"1"}` define onde a Kiza divulga (Mega). Valida permissão.

### POST `/painel/api/parceiros/enviar`  `{"guild_id":"456"}`
Cria a solicitação (status `em_analise`, vira mensagem com Aprovar/Recusar no canal privado da equipe, no Discord). Barra duplicata (409), campos faltando (400)
e quem não gerencia o servidor (403). Sem código: a prova de responsabilidade é o login.

### GET `/painel/api/parceiros/status?guild_id=456`
`{"status":"...","modalidade":"...","historico":[{"quando":1763000000,"texto":"A equipe aprovou."}],"mensagem_equipe":null,"pendencias":["descricao"|"banner"|"texto"]}`
(`pendencias` = edições públicas aguardando aprovação.)

## 2. Painel do parceiro ativo (sessão + ser responsável pela parceria)
- POST `/painel/api/parceiros/renovar` `{"guild_id"}` → reposta o post no `#parcerias` (1x a cada 7 dias; senão 429 com `"liberado_em"`).
- POST `/painel/api/parceiros/pausar` | `/reativar` | `/sair` `{"guild_id"}` (sair = encerra e a Kiza deixa o servidor).
- PUT `/painel/api/parceiros/editar` mesmo corpo do rascunho, só campos públicos; ficam pendentes até a equipe aprovar.
- GET `/painel/api/parceiros/estatisticas?guild_id=456` → `{"entradas_mes":[{"mes":"2026-11","vulpus_no_parceiro":4,"parceiro_na_vulpus":9}],"divulgacoes":12,"proxima":1763100000|null}` (só contagens).
- GET `/painel/api/parceiros/previa?guild_id=456` → `{"embed":{"titulo":"","descricao":"","cor":"#e5731c","banner":"url|null","logo":"url|null","convite":""}}` (como o post vai aparecer).

## 3. Público
- GET `/site/parceiros` (já existe): `{"parceiros":[{"nome","descricao","convite","icone","desde","modalidade":"mega","pagina":"slug|null"}],"atualizado_em"}`. (campo novo `pagina`.)
- GET `/site/pagina/<slug>` → página personalizada publicada (ver 4) ou 404.
- GET `/p/<slug>` (HTML servido pelo bot): meta tags OG (título, descrição, imagem) para o link colado no Discord, e redireciona o navegador para `https://site-production-f47b.up.railway.app/p/?u=<slug>`.

## 4. Páginas personalizadas (parceiro e Kitsune; sessão para editar)
Um motor só. Nada de HTML/CSS/JS livre: a página é uma lista de **blocos** com opções fixas.
```
{ "slug":"toca-do-lobo", "tipo":"parceiro|kitsune", "status":"rascunho|pendente|publicada|derrubada",
  "tema":"madeira|pergaminho|noite|floresta|brasa|neve", "fonte":"alegreya|fredoka|nunito|silkscreen",
  "cor":"#RRGGBB", "fundo":"id da galeria (cena/banner/textura)|null", "titulo":"até 60", "bio":"até 300",
  "blocos":[
    {"tipo":"texto","titulo":"até 60","texto":"até 1200"},
    {"tipo":"links","itens":[{"rotulo":"até 40","url":"https://...","icone":"discord|youtube|twitch|tiktok|instagram|twitter|github|site|loja|doacao|outro"}]},
    {"tipo":"cartao_discord"},                      // parceiro: dados ao vivo do servidor aprovado (ícone, nome, membros, convite)
    {"tipo":"cartao_minecraft"},                    // kitsune: nick, nível, Caudas, tempo de jogo, clã (dados públicos do perfil, respeitando privacidade)
    {"tipo":"galeria","itens":["id da galeria", ...]},
    {"tipo":"citacao","texto":"até 200","autor":"até 40"},
    {"tipo":"separador"} ] }
```
Limites: 12 blocos, 20 links no total, URLs `https` apenas (o bot bloqueia encurtadores e domínios da lista de bloqueio, `javascript:`, `data:`).
- GET `/painel/api/pagina/minha?tipo=parceiro|kitsune&guild_id=` → rascunho/publicada do usuário (ou `null`). PUT mesma rota salva (valida; 400 com `erros`).
- GET `/painel/api/pagina/slug?valor=toca&tipo=` → `{"livre":true|false,"sugestao":"toca-2"}` (3..30, `a-z0-9-`, reservados bloqueados).
- POST `/painel/api/pagina/publicar` `{"tipo","guild_id"}`: **Kitsune** publica na hora (precisa do cargo Kitsune); **parceiro** vai para `pendente` e a equipe aprova no Discord.
- GET `/painel/api/pagina/galeria` → `{"fundos":[{"id":"cena-toca","rotulo":"A toca","url":"https://site.../img/cenas/toca.webp"}],"temas":[...],"fontes":[...]}` (lista fechada que o editor mostra).
- POST `/site/pagina/<slug>/denunciar` `{"motivo":"curto"}` (sem login, rate limit forte) → vai para a equipe.
- Staff (Discord): derrubar/restaurar página, aprovar pendentes, fila de denúncias.
