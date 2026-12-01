# Entrega da FASE 04 — cadastros e administração

01/12/2026, America/Cuiaba. O pedido de próxima etapa autorizou o desenvolvimento após a FASE 03. Implementação e testes locais entregues; Supabase real continua pendente, conforme preferência anterior do usuário. FASE 05 não iniciada.

## Funcionalidades

Painel **Cadastros do grupo**, em Minha conta, visível somente para ADMIN aprovado. Criação, busca, paginação, edição e arquivamento de jogadores, heróis, aliases, associações Steam e metadados de partidas. Auditoria administrativa somente leitura com valores anteriores e novos. Aprovação/bloqueio de usuários e decisão de vínculos da FASE 03 foram preservados.

Arquivar substitui exclusão física, preservando IDs, relacionamentos e histórico. Uma edição exige a revisão que o administrador leu; revisão antiga retorna 409 sem sobrescrever alterações concorrentes. Gravação e auditoria ocorrem na mesma transação.

Aliases usam NFKC/casefold/espaços normalizados para impedir duplicação no mesmo destino. Alias igual entre jogadores diferentes não causa mesclagem automática. Account ID Steam deve ser decimal positivo de 32 bits e é único, inclusive quando arquivado. Isso não vincula conta web por si só e não consulta a Steam. SteamID64 e integração automática permanecem para a aquisição de dados.

Herói pode ter ID externo desconhecido, mantido null; o catálogo não é preenchido com IDs inventados. Partidas nesta fase são **rascunhos privados de metadados**: nome, data com fuso quando conhecida, duração, vencedor e observações opcionais. Não são partidas competitivas validadas e não geram estatísticas, ratings ou publicação. As dez participações, validação e importação pertencem às fases 05/06.

## Arquivos e banco

Novos `catalog_models.py`, `catalog_routes.py`, `CatalogAdmin.tsx`, testes backend/frontend e teste de navegador com sessão/API exclusivamente de fixture. Atualizados auth_models, auth_routes, account_service, provisionamento de grants, estilos, painel da conta e metadata de versão da API. Fixture de autenticação de testes movida para conftest para reutilização, sem alterar o produto.

Migration **d0d32a34443d**, posterior a e201ecb98ae3: `app_heroes`, `app_aliases`, `app_steam_accounts`, `app_match_drafts`, FKs, unicidade, índices; active/revision em app_players e before_values/after_values JSON em app_audit_logs. Migration anterior preservada. RLS das novas tabelas permite somente ADMIN; jogadores aprovados mantêm leitura dos jogadores ativos pela API, sem escrita administrativa.

As tabelas demo e o seed de 14/100/1.000 não foram convertidos nem alterados para servir de cadastro real. Arquivar jogador impede novas solicitações de vínculo; não remove vínculos anteriores. Aliases/contas filhos são preservados: a futura importação deve avaliar a atividade do destino, sem inferir identidade apenas pelo alias.

## Segurança

Cada rota exige JWT verificado, status/papel no banco e RLS, incluindo chamadas diretas à API. Query de busca parametrizada trata `%` como caractere literal. Modelos de entrada proíbem campos extras, datas sem timezone e valores inválidos. Não há rota DELETE física, promoção de usuário, desativação de RLS ou login administrativo fictício nesta fase. Auditoria não aceita alteração por API.

Sessões do navegador usadas nos testes de UI são deliberadamente sintéticas e aceitas apenas pela API interceptada do próprio teste; não passam na API real. Testes de autorização usam JWTs criptograficamente assinados e banco PostgreSQL real, separados da inspeção visual. Nenhum segredo, conta Supabase real ou dado do grupo foi incluído.

## Validações executadas

- **69 testes Python aprovados**, em SQLite e PostgreSQL embarcado 18.6; três skips são somente variantes RLS no SQLite. Cobertura global **91%** (916/1.009 instruções); módulo de rotas de catálogo 95%.
- Casos: criação/edição/arquivamento, revisão antiga, auditoria antes/depois, busca literal, horário UTC, duplicidade de aliases/Steam, FK/destino inválido, data sem fuso, rascunho sem publicação e negação de acesso/escrita para PLAYER no HTTP e PostgreSQL.
- **15 testes Vitest aprovados**, incluindo criação, arquivamento com revisão e feedback de conflito; os testes da conta foram preservados.
- **10 testes Playwright aprovados** na rodada final após ajuste de layout (14,5 s), com fluxos administrativos controlados, desktop e celular emulado, além de regressões da fundação/conta.
- Ruff, formatação Python, Mypy strict (17 arquivos fonte), ESLint, Prettier, TypeScript e build verificados. Alembic upgrade aplicado no banco demo local e check sem mudanças pendentes.

Supabase, callbacks, e-mails, Storage, Docker/Compose e CI remoto continuam não homologados. A suíte Python observada levou aproximadamente 29 s; são tempos de teste, sem benchmark de produção ou garantia de carga. Build observado: JavaScript principal aproximadamente 437 kB (133 kB gzip), Auth sob demanda 219 kB (57 kB gzip), CSS aproximadamente 41 kB (10 kB gzip).

## Uso e configuração

Para iniciar a versão local no Prompt de Comando:

```bat
cd /d "C:\Users\joao.sauer\Documents\X5gaita"
.venv\Scripts\python.exe scripts\serve_local.py
```

Em outro terminal:

```bat
cd /d "C:\Users\joao.sauer\Documents\X5gaita\frontend"
npm.cmd run dev
```

Abrir http://127.0.0.1:5173/#account. Sem Supabase, permanece a tela de configuração ausente. Os cadastros não ficam disponíveis anonimamente na demonstração. Para uso real, seguir [auth-setup.md](auth-setup.md), autenticar como ADMIN e abrir Cadastros do grupo.

Em ambiente de contas já preparado, aplicar a nova migration usando a conexão administrativa e executar novamente o provisionamento de grants para incluir as novas tabelas:

```bat
.venv\Scripts\alembic.exe -c backend/alembic.ini upgrade head
.venv\Scripts\python.exe -m nqs_plus_dota_stats.account_admin grant-runtime --role nqs_request --login NOME_DO_LOGIN_DE_APLICACAO
```

Usar o nome real do login configurado, sem senhas na linha de comando. Não recriar o ADMIN, relaxar RLS ou usar conexão proprietária na API. Não foi provisionado nenhum ambiente externo nesta entrega.

Listagens usam páginas de 50, com limite máximo de 200 por requisição; seletores de destino carregam até 200 registros por tipo. Esse limite atende o grupo inicial, mas deverá ganhar busca paginada caso o catálogo supere esse tamanho. Nenhuma dependência nova foi necessária.

## Próxima etapa

FASE 05 proposta: importação Excel e cadastro manual normalizado, reconciliação, prévia/validação e confirmação administrativa; replay continua pendente até existir arquivo real autorizado. Aguardar autorização antes de iniciar. A ativação do Supabase para uso real permanece uma pendência separada.
