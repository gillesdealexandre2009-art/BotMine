# Cérebro v2: checklist e estado

Branch: `cerebro-v2`. Para retomar: leia este arquivo e siga do primeiro item não marcado.

- [x] Fase 2a: camada de provedores (`cerebro/provedores.py`): Google, NVIDIA, Groq, OpenRouter, Vercel; cadeia, balde por minuto, disjuntor. Teste: `tests/test_cerebro_provedores.py`.
- [x] Ferramenta de teste real: `python -m tools.testar_provedores` (usa as chaves do ambiente, nunca imprime chave).
- [ ] Fase 1: eval (`tests/cerebro_eval/`, `python -m tools.cerebro_eval`) + linha de base em `docs/CEREBRO_V2_BASELINE.md`
- [ ] Fase 2b: config (CEREBRO_PROVEDOR/MODELO/FALLBACKS/PERFIL), preço desconhecido sem usar o do Opus, ligar o cog à camada nova mantendo a Anthropic
- [ ] Fase 3: recuperação (BM25/FTS5) sobre `kiza/conhecimento`, prompt enxuto, perfis fraco/médio/forte
- [ ] Fase 4: pré-filtro de segurança, roteador de intenção, respostas determinísticas
- [ ] Fase 5: validador/reparador e aterramento
- [ ] Fase 6: exemplos few-shot (aprovados pelo dono)
- [ ] Fase 7: memória v2 e contexto v2
- [ ] Fase 8: /status, painel no site, IA por servidor parceiro, README e .env.example

Variáveis (Railway): `GOOGLE_API_KEY`, `NVIDIA_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `VERCEL_AI_GATEWAY_KEY`.
