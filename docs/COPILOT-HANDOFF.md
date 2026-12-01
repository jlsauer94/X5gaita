# Transição para Copilot — NQS+ Dota Stats

Estado registrado em **01/12/2026**, após avanços locais das FASES 08–17. FASES 06–07 entregues; 08–17 são incrementos parciais, não fases totalmente homologadas. Preparado para continuidade sem depender da memória deste chat. O usuário prefere respostas breves e economia de créditos.

## Começar aqui

Abra a pasta **C:\Users\joao.sauer\Documents\X5gaita** no editor. Repositório Git `main` está ligado a `https://github.com/jlsauer94/X5gaita.git`. Commits/push são solicitados a cada fase concluída; manter segredos, bancos, replays e dados privados fora do Git.

Leia primeiro `AGENTS.md`, este guia e `docs/phase-06-delivery.md`. Consulte `README.md`, `ROADMAP.md` e documentos específicos conforme a tarefa. A especificação original está preservada em `docs/master-spec-v2.txt`; é visão do produto completo, não descrição do que já funciona. Documentos da FASE 00 são propostas, enquanto relatórios de entrega registram implementações e testes efetivos.

O usuário autorizou integrar o projeto Supabase existente na FASE 05A, além dos incrementos locais. Não criar serviços/contas externas nem pedir segredos; não implementar replay sem POC, ML avançado ou CS2 sem autorização específica. Marque avanços parciais como tais.

### FASE 05A — entrega atual

O usuário confirmou a credencial administrativa; a conexão foi validada sem alterar `MIGRATION_DATABASE_URL`. Migrations remotas estão no head `ed495da5e583`; a checagem final confirmou `DATABASE_URL` em `nqs_runtime`, sem superuser, privilégios elevados herdados, `BYPASSRLS`, criação de banco ou propriedade de tabelas oficiais. `nqs_request` é `NOLOGIN`. RLS remota foi conferida em 17 tabelas `app_*` e 5 tabelas `demo_*`; testes negaram leitura demo, escrita não autorizada no catálogo e autopromoção. O usuário confirmou cadastro/callback e concluiu recuperação real por e-mail. A conta está APPROVED/ADMIN e o painel foi carregado autenticado.

`AUTH_ENABLED=true` está somente no `.env` local, `DEMO_MODE=false`; `MIGRATION_DATABASE_URL` não foi alterada. API em `http://127.0.0.1:8000` e frontend responde em `http://127.0.0.1:5173`. `/api/v1/health` e `/api/v1/auth/config` responderam 200. CORS inclui os dois hosts locais. A API foi iniciada com `scripts/serve_local.py`, que reaplicou `alembic upgrade head` sem erro. O bootstrap CLI promoveu a conta verificada a APPROVED/ADMIN após autorização do usuário; role/status e auditoria foram verificados no banco.

**Data API/PostgREST:** `PGRST002` é pendência não impeditiva. Busca nos fontes/testes não encontrou `/rest/v1` ou `.from()`; Supabase JS trata Auth e dados passam por FastAPI/SQLAlchemy/PostgreSQL. O toggle da Data API no Dashboard não foi confirmado. A resposta HTTP 503 não prova segurança nem desativação; recomenda-se desabilitar a Data API se estiver habilitada, pois o app não a utiliza.

**Limites restantes:** o usuário recebeu e concluiu a recuperação real por e-mail; a interface confirmou a senha atualizada. Entrega de e-mail real foi confirmada pelo fluxo, mas os parâmetros SMTP e Site URL/allowlist não foram inspecionados diretamente. No painel real não há publicação oficial disponível. Nenhum dado competitivo privado foi importado ou publicado.

## O que está feito

| Fase | Entrega local |
| --- | --- |
| 00 | Planejamento, arquitetura, segurança, contrato e fórmulas preliminares |
| 02 | FastAPI/React, migrations, interface responsiva e demo isolada: 14 jogadores fictícios, cem partidas e mil participações |
| 03 | Integração preparada para Supabase Auth, JWT verificado, perfis, aprovação/bloqueio, vínculos, ADMIN inicial por CLI e revogação de sessão |
| 04 | Cadastros ADMIN de jogadores/heróis/aliases/Steam/rascunhos, revisão otimista, arquivamento e auditoria |
| 05 | Manual/XLSX, template de três abas/aba única mapeada, validação, prévia, conflitos/duplicatas, confirmação, original preservado e rollback |
| 05A | Supabase Auth/JWT, migrations remotas, papéis restritos/RLS, bootstrap ADMIN e recuperação real de senha homologados; Data API não usada, toggle não confirmado |
| 06 | Motor básico versionado, execuções idempotentes, snapshots completos, publicação/restauração atômicas e painel básico em Minha conta |
| 07 | Dashboard/perfis publicados, filtros básicos, estados vazio/loading/erro e navegação responsiva |
| 08-17 | Incrementos parciais: detalhes básicos, draft/cobertura, combinações, sinergia/rivalidades, Elo, balanceamento, recordes e CSV/JSON; ver lacunas em `docs/phase-08-17-delivery.md` |

00A/01 (viabilidade/parser de replay) foram adiadas; fases independentes do Dota foram autorizadas individualmente. O recorte 05 **não** inclui adaptadores replay/API externa. Nada autoriza todas as fases futuras em conjunto.

FASE 05A homologada para o fluxo atual; Auth está ativo apenas no `.env` local, `DEMO_MODE=false`, e a conta inicial foi aprovada como ADMIN. O acesso real ao painel foi validado após recuperação de senha concluída pelo usuário. A demo permanece independente; nenhuma partida privada foi importada e nenhuma publicação oficial está disponível. `PGRST002` é não impeditivo; app não consome PostgREST e o toggle Data API não foi confirmado. Consulte `docs/phase-05a-delivery.md`.

## Mapa do código

Backend: `backend/src/nqs_plus_dota_stats/`.

- `main.py`, `config.py`, `database.py`: aplicação, configuração fail-closed e conexão.
- `demo.py`, `models.py`, `repository.py`: dados sintéticos `demo_*`, separados do domínio real.
- `jwt_auth.py`, `account_service.py`, `auth_models.py`, `auth_routes.py`, `account_admin.py`: identidade, autorização, contas, bootstrap e grants.
- `catalog_models.py`, `catalog_routes.py`: cadastros reais e auditoria antes/depois.
- `import_schema.py`: contrato executável `import-0.1.0`; `excel_import.py`, `import_service.py`, `import_routes.py`, `import_models.py`: ingestão e ciclo de vida.
- `statistics_engine.py`: fórmulas `basic-1.0.0` e módulos avançados versionados. `publication_routes.py`: snapshots, simulador de balanceamento e exportações autenticadas.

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

Suíte combinada local SQLite/PostgreSQL embarcado: 99 testes passaram e 4 foram ignorados nas variantes SQLite que exigem privilégios PostgreSQL; cobertura total 92%. RLS/PostgreSQL local passou. A FASE 05A aplicou migrations no Supabase real, verificou RLS/runtime e bootstrap ADMIN auditado; recuperação real foi concluída e o painel autenticado validado pelo usuário. Verificações finais adicionais: migrations no head, privilégios runtime limitados, API health/Auth/frontend 200, demo 404 e rotas privada/admin sem JWT 401. Nenhuma suíte completa foi repetida nesta atualização documental. No incremento frontend anterior, 21 Vitest, 12 Playwright, ESLint, build TypeScript/Vite e Prettier passaram.

Na raiz, PowerShell:

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
.\.venv\Scripts\python.exe -m ruff check backend/src backend/tests backend/migrations scripts
.\.venv\Scripts\python.exe -m mypy --config-file backend/pyproject.toml
.\.venv\Scripts\python.exe scripts/test_postgres.py --cov=nqs_plus_dota_stats --cov-report=term
```

Em frontend: `npm.cmd run lint`, `npm.cmd test`, `npm.cmd run build`, `npm.cmd run format:check`, `npm.cmd run test:e2e`. Playwright usa Edge no Windows e servidores próprios 5181/8011, sem reutilizar 5173/8000. PostgreSQL embarcado 18.6 roda sob `.tmp`, com schemas de teste e sem instalar serviço Windows. Nunca apontar testes para produção.

Testes de UI interceptam API/SDK e não comprovam Supabase real. A sessão/Auth real, migrations e RLS/runtime remoto foram verificados conforme acima. Data API remoto não foi homologado e não é dependência do app; Docker/PostgreSQL 17, Linux/CI remoto e aparelhos físicos **não foram homologados**.

## Limites e próxima etapa

Importação: 2 MiB/cem partidas por lote, 5 × 5, formato XLSX ou manual. Motor síncrono: até mil partidas; sem fila, progresso persistente ou registro persistente de runs falhos. Sem benchmark de produção do motor. Há um benchmark de prévia Excel em `scripts/benchmark_import.py`, documentado na entrega 05; não confundir com benchmark de publicação.

Pendências: confirmar o toggle Data API no Dashboard e desativá-lo se estiver habilitado; auditoria independente dos parâmetros SMTP (o envio real já foi confirmado); replay autorizado/00A/01/14/15, Docker/PostgreSQL 17, coleta externa e implantação/backup. ML 19 e domínio CS2 20 continuam fora de escopo/autorização.

FASE 07 entregue. FASES 08–17 possuem incrementos locais parciais, descritos em `docs/phase-08-17-delivery.md`. Uma mudança de algoritmo exige novo run; somente ADMIN pode publicar um novo snapshot. Usuários aprovados veem o snapshot corrente sem consulta a cadastros atuais.

Elo/rankings, combinações/sinergias têm incrementos parciais locais nas fases 10–12. ML avançado e CS2 exigem autorização e dados adequados. Não resolver ausência de replay inventando extração ou simulando sucesso externo.

Ao terminar uma fase: atualizar README, CHANGELOG, ROADMAP e instruções quando necessário; registrar arquivos/banco/funcionalidades, testes realmente executados, limites e comandos; parar no limite autorizado.

## Texto para a primeira conversa

> Estou continuando o NQS+ Dota Stats. Leia AGENTS.md e docs/COPILOT-HANDOFF.md. FASES 05A–07 homologadas/entregues; 08–17 têm avanços parciais. Não iniciar nova fase sem autorização. A FASE 05A confirmou account ADMIN, recuperação de senha/e-mail real, migrations e runtime/RLS restritos; veja `docs/phase-05a-delivery.md`. `PGRST002` é pendência não impeditiva; app não usa PostgREST e o toggle Data API não foi confirmado. Antes da FASE 08, analisar replay 00A/01; ver `docs/replay-poc.md`. Preserve segurança, isolamento demo/real e snapshots. Não implemente parser, ML avançado ou CS2 sem autorização específica.
