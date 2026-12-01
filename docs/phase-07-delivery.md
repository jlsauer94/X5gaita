# FASE 07 - dashboard e perfis publicados

Autorizada e entregue localmente em 01/12/2026.

## Entrega

- Alternância explícita entre demo e ambiente real: a demo continua usando o endpoint sintético; contas aprovadas em ambiente sem demo usam `GET /api/v1/publications/current`.
- Sem publicação: estado vazio informa pendência administrativa e nunca substitui o resultado por dados fictícios.
- Indicadores publicados: partidas, jogadores com partidas, participações e heróis registrados.
- Visão geral: líderes por vitórias, win rate e gráfico textual de heróis mais escolhidos.
- Jogadores: busca existente, mínimo de partidas, tabela com partidas, vitórias, WR, KDA agregado e cobertura KDA; perfil básico selecionável.
- Partidas: filtro por vencedor, paginação em dez registros e duração em formato minuto/segundo.
- Heróis: busca, picks, vitórias, win rate e pick rate.
- Nome, versão, publicação e cadastros são apresentados como dados do snapshot histórico, não enriquecidos por cadastros atuais.

## Arquivos

- `frontend/src/auth/PublishedDashboard.tsx`: componente de dashboard publicado e estados.
- `frontend/src/auth/PublishedDashboard.test.tsx`: testes unitários de publicação vazia e snapshot.
- `frontend/src/App.tsx`: integração da seleção real, navegação e aviso de snapshot.
- `frontend/src/styles.css`: barras, linhas selecionáveis, paginacao e responsividade compartilhada.

Nenhuma migration ou endpoint novo foi necessário. Não foram implementados Elo, combinações, sinergia, ML, replay/API externa ou detalhes ampliados de partidas.

## Validação

- 19 testes Vitest aprovados.
- 12 testes Playwright desktop/mobile aprovados em 5181/8011.
- ESLint aprovado.
- Build de produção aprovado.
- Prettier aprovado.

Não foram executados Supabase remoto, callbacks/e-mails reais, Docker/Compose nem aparelhos físicos nesta fase.
