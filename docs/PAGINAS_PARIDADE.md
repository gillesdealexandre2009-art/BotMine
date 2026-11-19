# Páginas pessoais da VULPUS: matriz de paridade com o guns.lol

Fontes: documentação pública (help.guns.lol, via busca), as imagens enviadas pelo dono (pasta IMGSGUNS) e a descrição que ele colou. **Não inspecionamos o código nem o painel do guns.lol** (exigem login e bloqueiam acesso automático). Onde o guns.lol é premium, comparamos só o recurso. Nenhum código, marca ou texto foi copiado: a identidade visual é a da VULPUS.

Legenda: ✅ feito e testado · 🟡 parcial · ❌ não feito (com motivo e alternativa).

| Grupo | Recurso | Estado | Observação |
|---|---|---|---|
| A Layouts | 5 layouts (Clássico, Moderno, Minimalista, Elegante, Portfólio) | ✅ | Distintos de verdade (conferido em fotos, PC e celular) |
| A | Banner, borda (cor/espessura/opacidade/estilo/animada), raio, largura | ✅ | |
| A | Segunda aba com widgets, nomes das abas | ✅ | Teclado e leitor de tela (tablist) |
| A | Reordenar widgets/links (arrastar e botões) | ✅ | |
| B Visual | Fundo imagem/GIF/vídeo/gradiente/cor/galeria, brilho, desfoque, escurecer | ✅ | Vídeo toca mudo; sem movimento para quem pede "reduzir movimento" |
| B | Avatar (forma/tamanho/borda), banner | ✅ | |
| B | Fontes (7 + **upload de fonte própria**), tamanho, espaço entre letras | ✅ | |
| B | Cores, gradiente no nome, transparência e vidro do cartão | ✅ | Aviso de contraste (WCAG 4,5:1) |
| B | Efeitos: fundo (5), nome (4), cursor (rastro/imagem própria), entrada (4), ícones (3) | ✅ | Canvas leve, para quando a aba some |
| B | Volume do vídeo/áudio | ✅ | |
| C Mídia | Imagem, GIF, vídeo, áudio, banner, avatar, cursor, fonte; pastas; trocar/apagar/reusar; "em uso" | ✅ | Validação por bytes, imagens regravadas, limites por tipo e por pessoa (60 MB, 80 arquivos), Range para áudio/vídeo |
| C | Transcodificação/otimização de vídeo e áudio | ❌ | Sem ffmpeg no servidor. Alternativa: limites de tamanho e formatos web (MP4/WebM, MP3/OGG/WAV/M4A) |
| D Música | Faixas, título/artista/capa, player (3 estilos), volume, aleatório, repetir, autoplay | ✅ | Autoplay só depois de um toque (regra dos navegadores): por isso o portão |
| D | Integrações externas | ✅ | Link externo vira botão "ouvir em…" (YouTube, Spotify, SoundCloud, Bandcamp, Deezer, Apple). Música enviada exige declarar direitos |
| E Bio | Digitação com vários textos, velocidades, pausa, estilo, ordem, embaralhar | ✅ | |
| F Links | 20 redes, ícone próprio, ordem, alinhamento, modo lista/grade/ícones, esconder, copiar texto, títulos, descrições, estilo e cor por link, contagem de cliques | ✅ | Domínio validado por rede; só https |
| F | PlayStation/Xbox/Last.fm/Patreon/Bluesky/Telegram… | ✅ | Como links (não widgets) |
| G Widgets | Relógio/fuso, clima (Open-Meteo), GitHub, Roblox, YouTube (RSS), servidor do Discord, Minecraft, projetos, habilidades, sobre, visitas | ✅ | Busca no servidor + cache; falha vira "indisponível", nunca dado inventado |
| G | Presença do Discord, jogando agora e Spotify "ouvindo agora" | 🟡 | Via Lanyard (gratuito): a pessoa entra uma vez em discord.gg/lanyard. O bot não tem a intent de presença |
| G | Last.fm | 🟡 | Precisa da chave `LASTFM_API_KEY` no Railway; sem ela o widget diz que está indisponível |
| G | Spotify (OAuth), Twitch ao vivo, Telegram (feed) | ❌ | Exigem login/chave do dono da conta ou bot. Alternativas: Spotify pelo Discord, Twitch e Telegram como links |
| G | Letras de música sincronizadas | ❌ | Direitos autorais e sem API livre confiável |
| H Selos | Selos verificados (staff, Kitsune, parceiro, Mega, veterano) + concedidos pela equipe (fundação, destaque, evento, campeão…) + **medalhas por cargo** (setup) | ✅ | A pessoa nunca se dá selo oficial; só escolhe mostrar |
| H | Selos próprios (até 3) | ✅ | Marcados "da própria pessoa", sem o visto |
| H | Comando da equipe para conceder selos | ✅ | `/selo conceder`, `/selo remover`, `/selo ver` (permissão de parcerias); medalhas por cargo em `/setup` |
| I Modelos | Criar a partir da página, público/não listado/privado, buscar, filtrar por tag, ordenar, favoritar, prévia com o SEU conteúdo, aplicar só partes, editar, apagar | ✅ | Só o visual vai: textos, links, músicas, mídia e widgets nunca são tocados |
| J Análises | Visualizações, únicos, média diária, cliques, CTR, links mais clicados, origem, dispositivos, gráfico, comparação com o período anterior | ✅ | Sem IP guardado; robôs e o dono não contam; metodologia na tela |
| J | Países | ❌ | O servidor (Railway) não recebe localização do visitante. Não inventamos |
| K URLs | Até 3 endereços extras, trocar o principal (antigo vira alias), link curto, QR (SVG/PNG) | ✅ | |
| K | Domínio próprio | ❌ | Depende de DNS e da hospedagem (Railway/site). Documentado no editor |
| L SEO | Título, descrição, imagem de compartilhamento (própria ou gerada 1200×630), favicon, cor do tema, Open Graph/Twitter, JSON-LD, canonical, indexável sim/não, sitemap | ✅ | HTML gerado no servidor em `/p/<endereço>` |
| Extra | Explorar (busca, ordem, destaques da equipe, aleatório), favoritos | ✅ | |
| Extra | Mural de recados moderado (sem links, espera, limite diário, dona e equipe apagam) | ✅ | |
| Extra | Desfazer/refazer, prévia por tamanho de tela, portão "clique para entrar" | ✅ | |
| Extra | Construtor livre (camadas, redimensionar, múltiplas colunas livres) | ❌ | Escopo muito maior. Entregue: 5 layouts, largura por widget, 2 abas, reordenação |
| Extra | Seguir pessoas, reações, presentes, notificações | 🟡 | Favoritar páginas e mural existem; seguir/reações/presentes ficam para a próxima versão |

## Segurança (resumo)
- Nada de HTML, CSS ou JavaScript livre: tudo é lista fechada, número com limite, cor `#rrggbb`, id de mídia da própria pessoa ou link https validado.
- Upload: tipo pelos bytes, limites, regravação de imagens, id aleatório de 96 bits, `Content-Type` fixo, `nosniff`, CSP sem script, quota e limite de envio por minuto.
- Widgets: endereços fixos no servidor (nunca o navegador do visitante chama terceiros), cache, limite de pedidos.
- Analytics e mural: sem IP armazenado, limites por IP/pessoa, robôs ignorados.
- CSP do site: `media-src` e `font-src` só com a API; imagens só da API e de CDNs fixas.

## Testes
Pytest: banco (analytics, alias, modelos, mural, selos, medalhas), validadores (mídia e v2), API completa. Navegador real (Chrome + API real local): `tools/teste_paginas.mjs` no repositório do site.
