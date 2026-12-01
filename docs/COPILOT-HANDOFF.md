# Transição para Copilot — NQS+ Dota Stats

Estado registrado em **01/12/2026**, após entrega local das FASES 06 e 07. Preparado para continuidade com Copilot Fusion ou outro modelo, sem depender da memória deste chat. A escolha de modelo não altera escopo ou autorizações. O usuário prefere respostas breves e economia de créditos.

## Começar aqui

Abra a pasta **C:\Users\joao.sauer\Documents\X5gaita** no editor. O código permanece nela: não é necessário recriar, enviar ou publicar o projeto. Na última verificação não havia repositório `.git` inicializado; não presuma existência de commits, remote ou backup. Não inicializar/enviar para GitHub como parte desta transição.

Leia primeiro `AGENTS.md`, este guia e `docs/phase-06-delivery.md`. Consulte `README.md`, `ROADMAP.md` e documentos específicos conforme a tarefa. A especificação original está preservada em `docs/master-spec-v2.txt`; é visão do produto completo, não descrição do que já funciona. Documentos da FASE 00 são propostas, enquanto relatórios de entrega registram implementações e testes efetivos.

**A transição não autoriza a FASE 08.** Primeiro reconheça o estado e aguarde uma instrução de trabalho. Não refaça as fases entregues nem avance automaticamente no roadmap.

## O que está feito

| Fase | Entrega local |
| --- | --- |
| 00 | Planejamento, arquitetura, segurança, contrato e fórmulas preliminares |
| 02 | FastAPI/React, migrations, interface responsiva e demo isolada: 14 jogadores fictícios, cem partidas e mil participações |
| 03 | Integração preparada para Supabase Auth, JWT verificado, perfis, aprovação/bloqueio, vínculos, ADMIN inicial por CLI e revogação de sessão |
| 04 | Cadastros ADMIN de jogadores/heróis/aliases/Steam/rascunhos, revisão otimista, arquivamento e auditoria |
| 05 | Manual/XLSX, template de três abas/aba única mapeada, validação, prévia, conflitos/duplicatas, confirmação, original preservado e rollback |
| 06 | Motor básico versionado, execuções idempotentes, snapshots completos, publicação/restauração atômicas e painel básico em Minha conta |
| 07 | Dashboard/perfis publicados, filtros básicos, estados vazio/loading/erro e navegação responsiva |
| 08-17 | Avanço local sobre snapshots: detalhes, draft, combinações, sinergia, rivalidades, Elo, balanceamento, recordes e exportações |

00A/01 (viabilidade/parser de replay) foram adiadas; fases independentes do Dota foram autorizadas individualmente. O recorte 05 **não** inclui adaptadores replay/API externa. Nada autoriza todas as fases futuras em conjunto.

**Não há Supabase real configurado**, conta externa criada ou dados privados do grupo importados. Login/cadastro reais ficam desativados até configurar. A demo funciona; a área ADMIN real requer conta verificada/aprovada e configuração correta. Testes usam identidades sintéticas; isso não é login de demonstração no produto. Não reutilizar fixtures como bypass.

## Mapa do código

Backend: `backend/src/nqs_plus_dota_stats/`.

- `main.py`, `config.py`, `database.py`: aplicação, configuração fail-closed, conexão; API informa fase 06.
- `demo.py`, `models.py`, `repository.py`: dados sintéticos `demo_*`, separados do domínio real.
- `jwt_auth.py`, `account_service.py`, `auth_models.py`, `auth_routes.py`, `account_admin.py`: identidade, autorização, contas, bootstrap e grants.
- `catalog_models.py`, `catalog_routes.py`: cadastros reais e auditoria antes/depois.
- `import_schema.py`: contrato executável `import-0.1.0`; `excel_import.py`, `import_service.py`, `import_routes.py`, `import_models.py`: ingestão e ciclo de vida.
- `statistics_engine.py`: fórmulas básicas `basic-1.0.0`; `publication_models.py`, `publication_routes.py`: snapshots, ativações históricas e ponteiro corrente.

Frontend: `frontend/src/App.tsx` contém a fundação/demo e alterna para o dashboard publicado em ambiente sem demo. `frontend/src/auth/PublishedDashboard.tsx` implementa dashboard e perfis publicados; `frontend/src/auth/` também contém sessão, Minha conta, cadastros, importação e publicação. `api.ts` faz requisições autenticadas/downloads. TanStack Query usa chaves privadas por usuário; logout limpa caches/sessão.

Migrations: `backend/migrations/versions/`, somente Alembic. Head **ed495da5e583**, após **7c4deb0c9a3c**. Tabelas reais principais: `app_profiles`, `app_user_roles`, `app_players`, catálogos, `app_import_batches`, `app_imported_matches`, `app_import_guard`, `app_statistical_runs`, `app_publications`, `app_publication_head`. Não manter migrations paralelas no Supabase.

## Regras que precisam ser preservadas

- JWT RS256/ES256 verificado; status/papel consultados no banco; RLS como segunda camada. Não aceitar HS256/service_role/metadados editáveis como papel.
- Runtime PostgreSQL sem owner/superuser/bypass, separado de migration/bootstrap. Nunca usar a conexão administrativa na API de contas reais.
- Edições de cadastro exigem revisão. Confirmar importação exige revisão/digest e revalidação; não mesclar conflitos automaticamente. Original binário, entrada bruta e payload confirmado são preservados.
- `app_import_guard` serializa alterações de catálogo, confirmação/revalidação/rollback, processamento e publicação. Publicação confere digest atual e expected_publication_id. Runs/publicações não recebem UPDATE/DELETE no runtime.
- Snapshot guarda partidas e cadastros históricos. Consultas públicas ao grupo usam exclusivamente o snapshot publicado; nunca enriquecer uma publicação antiga com nomes atuais. Restaurar exige execução já publicada e preserva histórico.
- Lotes usados em publicação ficam bloqueados para rollback. Falha de cálculo não substitui publicação nem deixa execução parcial.
- Ausências são null, sem estatísticas inventadas. Bans/contest têm universos próprios de cobertura. Fórmulas em `docs/statistics.md`; mudar versão antes de reprocessar com regra diferente.
- UI em pt-BR; timestamps UTC. Nunca versionar `.env`, replays, planilhas privadas, bancos, tokens ou artefatos de teste. Não pedir segredos no chat.

## Executar no Windows

No Prompt de Comando, primeiro terminal:

```bat
cd /d "C:\Users\joao.sauer\Documents\X5gaita"
.venv\Scripts\python.exe scripts\serve_local.py
```

Segundo terminal:

```bat
cd /d "C:\Users\joao.sauer\Documents\X5gaita\frontend"
npm.cmd run dev
```

Abrir http://127.0.0.1:5173 e http://127.0.0.1:5173/#account. API em 8000. Em PowerShell, usar `Set-Location` em vez de `cd /d`. Erros anteriores de caminhos ocorreram por executar comandos em `C:\Users\joao.sauer`, fora da raiz. Não encerrar processos do usuário para liberar portas sem necessidade; reiniciar a API existente manualmente quando preciso.

Python 3.12.10 e Node 24 foram usados. Dependências já instaladas localmente. Instalação limpa: Python da `.venv` com `-m pip install -r backend/requirements.lock`, seguido de `-m pip install --no-deps --no-build-isolation -e ./backend`; em frontend, `npm.cmd ci`. Preservar versões fixadas, sem instalações globais. Para Supabase, seguir `docs/auth-setup.md`, sem criar projeto/conta externa automaticamente.

## Validação e evidência

Última rodada de código da FASE 07: **19 testes Vitest e 12 Playwright aprovados**; ESLint, build de produção e Prettier passaram. Histórico anterior Python registrava 95 testes aprovados e quatro skips PostgreSQL no SQLite, cobertura global 91% e motor básico 100%. Após alterações futuras, rodar verificações pertinentes e relatar resultados novos.

Na raiz, PowerShell:

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
.\.venv\Scripts\python.exe -m ruff check backend/src backend/tests backend/migrations scripts
.\.venv\Scripts\python.exe -m mypy --config-file backend/pyproject.toml
.\.venv\Scripts\python.exe scripts/test_postgres.py --cov=nqs_plus_dota_stats --cov-report=term
```

Em frontend: `npm.cmd run lint`, `npm.cmd test`, `npm.cmd run build`, `npm.cmd run format:check`, `npm.cmd run test:e2e`. Playwright usa Edge no Windows e servidores próprios 5181/8011, sem reutilizar 5173/8000. PostgreSQL embarcado 18.6 roda sob `.tmp`, com schemas de teste e sem instalar serviço Windows. Nunca apontar testes para produção.

Testes de UI interceptam API/SDK e não comprovam Supabase real. PostgreSQL/RLS local foi testado; Supabase hospedado, callbacks/e-mails, Data API remoto, Docker/PostgreSQL 17, Linux/CI remoto e aparelhos físicos **não foram homologados**. Não declarar esses itens concluídos.

## Limites e próxima etapa

Importação: 2 MiB/cem partidas por lote, 5 × 5, formato XLSX ou manual. Motor síncrono: até mil partidas; sem fila, progresso persistente ou registro persistente de runs falhos. Sem benchmark de produção do motor. Há um benchmark de prévia Excel em `scripts/benchmark_import.py`, documentado na entrega 05; não confundir com benchmark de publicação.

Pendências externas: replay autorizado/parser 00A/01/14/15, Supabase/Data API hospedada, Docker/PostgreSQL remoto, coleta externa, implantação/backup, base real para ML 19 e domínio CS2 20.

FASE 07 entregue: dashboard e perfis reais usam snapshots publicados, filtros básicos, indicadores, gráficos simples, loading/vazio/erro e navegação móvel. A demo continua isolada. Sem publicação real, a interface mostra pendência, nunca fallback sintético. FASE 08 (detalhes ampliados das partidas) aguarda nova autorização.

Elo/rankings avançados são fase 12; combinações/sinergias 10/11; ML e CS2 exigem autorização específica. Não resolver ausência de replay inventando extração ou simulando sucesso externo.

Ao terminar uma fase: atualizar README, CHANGELOG, ROADMAP e instruções quando necessário; registrar arquivos/banco/funcionalidades, testes realmente executados, limites e comandos; parar no limite autorizado.

## Texto para a primeira conversa

> Estou continuando o NQS+ Dota Stats nesta pasta. Leia AGENTS.md, docs/COPILOT-HANDOFF.md e os documentos phase-06-delivery.md e phase-07-delivery.md. A especificação original está em docs/master-spec-v2.txt. As fases 02–07 foram implementadas/testadas localmente; Supabase real e replay continuam pendentes. Preserve o código e as regras de segurança/snapshots. Seja breve e econômico. Primeiro confirme seu entendimento e aguarde instrução; não inicie a FASE 08 nem altere código sem nova autorização.
