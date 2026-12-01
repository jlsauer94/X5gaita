# FASE 06 — motor estatístico e publicação

Autorizada em 01/12/2026 pelo pedido “próxima etapa”, com preferência por execução/resposta enxutas. Implementação local sobre partidas manuais/Excel confirmadas; nenhuma conta externa, dado privado real ou publicação externa criada. FASE 07 não iniciada.

## Entrega

Motor Python básico `basic-1.0.0`: WR, KDA agregado e médio, participação/share de kills, share/patrimônio por minuto, médias de campos opcionais, picks/bans/contest/WR de heróis e Wilson 95%, conforme [statistics.md](statistics.md). Os avanços locais posteriores adicionaram versões separadas de análises; veja [fase 08–17](phase-08-17-delivery.md). Divisores zero retornam null quando indicado; KDA usa max(D,1). Opcionais não viram zero. Métricas opcionais e médias têm observações, elegíveis e cobertura; taxas de heróis registram seus denominadores. Bans/contest usam somente partidas com cobertura adequada. Picks não são duplicados pelo draft. Wilson usa proporções 0–1; WR/taxas usam porcentagens. Sem arredondamento interno.

Cada execução guarda snapshot JSON com partidas, origem/lote, ordem cronológica persistida, cadastros completos de jogadores/heróis/aliases/Steam e resultados. Ordem por início UTC, desempate pelo UUID persistido da partida. Hash inclui entradas, cadastros e versão; mesmo conteúdo retorna a mesma execução. Cadastros futuros não alteram snapshots existentes. Reprocessamento é explícito por POST, nunca automático ao editar cadastro.

ADMIN processa, revisa quantidade/versão e publica separadamente com motivo. O painel fica em Minha conta; membros aprovados veem uma tabela básica do snapshot publicado. A execução completa pode ser revisada pela API administrativa. Dashboard, gráficos e perfis completos pertencem à FASE 07.

Publicação usa lock compartilhado com importações/cadastros e expected_publication_id. Entradas diferentes da execução exigem reprocessar. Uma nova publicação troca o ponteiro em transação com auditoria e bloqueio de rollback dos lotes usados. Publicações antigas permanecem acessíveis. Restauração reativa somente uma execução anteriormente publicada, sem recalcular ou substituir seus nomes/estatísticas por cadastros atuais. Bloqueios de lotes publicados são conservados mesmo após restauração.

Falha no cálculo desfaz a transação, não cria execução parcial e mantém a publicação anterior. Processamento é síncrono; não há fila/background jobs, progresso persistente ou registro persistente de execução falha nesta entrega. Não há Elo (12), combinações/sinergia (10/11), ML, replay/API externa ou dados temporais avançados.

## Banco, segurança e arquivos

Migration **ed495da5e583**, após 7c4deb0c9a3c: `app_statistical_runs` (snapshot imutável), `app_publications` (ativações auditáveis) e `app_publication_head` (ponteiro singleton). Originais importados e demo permanecem separados.

RLS: ADMIN cria execuções/publicações e altera ponteiro; aprovados leem publicações e somente runs já publicados. Runtime não recebe UPDATE/DELETE para snapshots/ativações. Status e JWT continuam verificados no backend. Consulta histórica lê exclusivamente o snapshot. A API não admite edição de fórmula/papel ou JSON de resultado enviado pelo usuário.

Arquivos novos: `statistics_engine.py`, `publication_models.py`, `publication_routes.py`, migration, `test_publications.py`, `PublicationPanel.tsx` e teste correspondente. Integrações: auth routes/status, grants, metadata Alembic, versão da API, Minha conta e documentação. Nenhuma dependência nova.

## Validações

- **95 testes Python aprovados**, quatro skips de recursos PostgreSQL no SQLite, em SQLite e PostgreSQL embarcado 18.6. Cobertura global **91%** (1.662/1.818 instruções), motor 100%, rotas de publicação 91%. Rodada observada: 62,32 s.
- Fórmulas com zero deaths/zero totais, KDA agregado diferente da média, ausência opcional e cobertura, bans e Wilson conferidos com valores esperados.
- Idempotência, publicação antiga após mudança de nome, digest desatualizado, restauração, cálculo com falha, rollback bloqueado, duas publicações simultâneas, negação anônimo/PLAYER, RLS de run ainda não publicado e proibição SQL de alterar snapshot testados.
- **17 testes Vitest aprovados**: consulta de nomes históricos sem controles ADMIN e publicação com motivo/ponteiro esperado, além das regressões anteriores. Ruff, Mypy strict (25 fontes), ESLint e build executados.
- **12 testes de navegador desktop/celular aprovados** (29,2 s), com regressões existentes; o novo controle de publicação tem teste de componente com API controlada. Não confundir esses testes com autenticação Supabase hospedada. Migration incremental aplicada no banco demo e Alembic check sem diferenças; Ruff e formatação aprovados.

Limite de execução: mil partidas, processadas em memória sob lock; esse limite é operacional, não capacidade de produção comprovada. Nenhum benchmark novo de carga/memória do motor foi realizado. Tempos de suíte não são benchmark. Histórico/payloads grandes exigirão paginação/armazenamento e processamento em jobs antes de ampliar o limite. Listagem de runs: cinquenta por página; painel mostra primeira página.

Supabase remoto, callbacks/e-mails reais, Docker/Compose, CI remoto e aparelhos físicos não executados. Configuração Supabase continua pendente por escolha anterior; a demo não ganha resultados oficiais nem login fictício.

## Comandos e próxima fase

Na raiz, com Python da `.venv`:

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
.\.venv\Scripts\python.exe scripts/test_postgres.py --cov=nqs_plus_dota_stats --cov-report=term
```

Em ambiente de contas existente, repetir `python -m nqs_plus_dota_stats.account_admin grant-runtime --role nqs_request --login NOME_DO_LOGIN_DE_APLICACAO` com conexão administrativa, para as três tabelas novas. Não repetir bootstrap nem usar proprietário na API. Em frontend: `npm.cmd test`, `npm.cmd run lint`, `npm.cmd run build`, `npm.cmd run test:e2e`.

Iniciar normalmente com `.venv\Scripts\python.exe scripts\serve_local.py` na raiz e `npm.cmd run dev` em frontend; abrir http://127.0.0.1:5173/#account. Após configurar Supabase/ADMIN, confirmar importação → Processar partidas confirmadas → informar motivo → Publicar. Restauração exige run já publicado. API: POST/GET `/api/v1/admin/runs`, GET `/admin/runs/{id}`, POST `/admin/publication` ou `/admin/publication/restore`; leitura aprovada GET `/publications/current` e `/publications/{id}` (todos com prefixo `/api/v1`).

Próxima proposta: **FASE 07**, dashboard e perfis consumindo snapshots publicados, com filtros/estados vazios e gráficos. Aguardar autorização.
