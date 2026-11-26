# Instagram automático: como ligar o app da Meta

O `/instagram conectar` usa o **login oficial do Instagram** ("Instagram API with Instagram Login"). A pessoa autoriza, a Kiza lê as fotos e vídeos dela
(só leitura) e reposta os posts novos no canal do Instagram. Documentação da Meta: <https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login>

**Limites do Instagram (não são da Kiza):**
- Só contas **Business ou Creator** (grátis: no Instagram, Configurações › Tipo de conta e ferramentas › Mudar para conta profissional). Conta pessoal comum não tem mídia pela API.
- Só os posts de quem **conectou**. Não existe ler qualquer perfil público.
- Enquanto o app está em **modo de desenvolvimento**, só conecta quem for **Instagram Tester** do app. Para qualquer membro conectar, o app precisa de **Advanced Access** (revisão da Meta).

## 1. Criar o app (uma vez)
1. Entre em <https://developers.facebook.com/apps>, **Criar app**, tipo **Business** (ou "Outro" › Business).
2. No painel do app, **Adicionar produto › Instagram** e abra **API setup with Instagram login**.
3. Anote o **Instagram App ID** e o **Instagram App Secret** (aparecem nessa tela; são diferentes do ID do app da Meta).
4. Em **Business login settings**, em **OAuth redirect URIs**, cadastre exatamente:
   `https://botmine-production-70b0.up.railway.app/instagram/callback`
   (é `<PAINEL_URL>/instagram/callback`; se o `PAINEL_URL` do Railway mudar, mude aqui também).
5. Em **Funções do app › Funções**, adicione as contas de teste como **Instagram Testers** (cada pessoa precisa aceitar o convite em Instagram › Configurações › Apps e sites › Convites de testador).

## 2. Variáveis no Railway (serviço do bot)
| Variável | O que é |
|---|---|
| `INSTAGRAM_APP_ID` | o Instagram App ID |
| `INSTAGRAM_APP_SECRET` | o Instagram App Secret (**nunca** em código, chat ou print) |
| `KIZA_COFRE_CHAVE` | chave Fernet do cofre (a mesma da chave de IA). Gerar uma: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` |

Depois de salvar, o Railway reinicia o bot. `/instagram conectar` passa a funcionar para os **testers**.

## 3. Abrir para todos os membros (Advanced Access)
No painel do app › **Revisão do app › Permissões e recursos**, peça **Advanced Access** para `instagram_business_basic`. A Meta pede:
- **Política de privacidade** com endereço público (modelo abaixo; hospede numa página do site da Vulpus).
- **Ícone** do app e **categoria**.
- **Vídeo** (screencast de 1 a 2 min) mostrando: `/instagram conectar` no Discord → tela de login/autorização do Instagram → post novo aparecendo no canal.
- **Descrição do uso** da permissão (texto abaixo).
- Verificação do negócio pode ser pedida; se pedirem, é a verificação da Meta Business Suite.

**Descrição do uso (modelo, em inglês, que é como a Meta lê):**
> Vulpus is a Brazilian Minecraft community on Discord. Members who run an Instagram professional account can connect it so that their NEW public posts are
> automatically shared (image and caption, with a link back to Instagram) in a channel of the community. We request instagram_business_basic only to read the
> member's own media. We never publish to Instagram, never read messages or comments, and never share data with third parties. Members can disconnect at any time
> with a Discord command, which deletes their access token.

**Política de privacidade (modelo, em português, adapte e publique):**
> Quais dados usamos: o nome de usuário do seu Instagram e as suas fotos/vídeos públicos mais recentes (legenda, imagem e link), somente depois que você conecta a sua conta.
> Para que: repostar os seus posts novos no canal do Instagram do servidor da Vulpus no Discord.
> Onde ficam: o acesso (token) fica cifrado no banco do bot; as imagens repostadas ficam nas mensagens do Discord.
> Seus controles: `/instagram auto` pausa, `/instagram desconectar` apaga o acesso na hora, e você pode remover o app do Instagram em Configurações › Apps e sites. Também pode pedir
> a remoção dos posts repostados à equipe. Não vendemos nem compartilhamos dados.
> Contato: (e-mail da equipe).
Também é necessário um endereço de **exclusão de dados** (pode ser a mesma página explicando `/instagram desconectar`).

## 4. Como a Kiza usa a API (para conferir ou ajustar)
- Código: `utils/instagram_api.py` (cliente), `cogs/instagram.py` (comandos, laço de 10 min e renovação a cada 6 h), `site_api/instagram.py` (rotas `/instagram/entrar` e `/instagram/callback`).
- Fluxo: `/instagram conectar` guarda um `state` de uso único (15 min) e manda um botão-link → `/instagram/entrar` → login do Instagram → `/instagram/callback` troca o código por token curto, depois longo (60 dias), confere que a conta é profissional, guarda **cifrado** e **aprova o vínculo** (quem autoriza provou ser o dono do @).
- Posts: a cada 10 min a Kiza lê as 12 mídias mais recentes de cada conta, pega só as **mais novas que o marco** (`ultimo_ts`, que começa no momento da conexão: o que já existia não é repostado), no máximo 3 por vez, e reposta com a imagem anexada (não depende do link do Instagram, que expira). Vídeos e reels viram a capa com o link.
- Renovação: a cada 6 h renova os tokens que vencem em menos de 20 dias (a API exige token com mais de 24 h). Se o Instagram recusar (token revogado/vencido), a conta pausa e a pessoa recebe um aviso no privado para conectar de novo.
- **Pontos que a documentação da Meta deixa em aberto** e o código trata de forma defensiva: formato das respostas (direto ou dentro de `data`), se a **legenda** (`caption`) vem nesse tipo de login, e a validade de `media_url`. Confira na primeira conexão de verdade.
