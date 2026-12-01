# Transição para Copilot — NQS+ Dota Stats

Estado registrado em **01/12/2026**, após avanços locais das FASES 08–17. FASES 06–07 entregues; 08–17 são incrementos parciais, não fases totalmente homologadas. Preparado para continuidade sem depender da memória deste chat. O usuário prefere respostas breves e economia de créditos.

## Começar aqui

Abra a pasta **C:\Users\joao.sauer\Documents\X5gaita** no editor. Repositório Git `main` está ligado a `https://github.com/jlsauer94/X5gaita.git`. Commits/push são solicitados a cada fase concluída; manter segredos, bancos, replays e dados privados fora do Git.

Leia primeiro `AGENTS.md`, este guia e `docs/phase-06-delivery.md`. Consulte `README.md`, `ROADMAP.md` e documentos específicos conforme a tarefa. A especificação original está preservada em `docs/master-spec-v2.txt`; é visão do produto completo, não descrição do que já funciona. Documentos da FASE 00 são propostas, enquanto relatórios de entrega registram implementações e testes efetivos.

O usuário autorizou integrar o projeto Supabase existente na FASE 05A, além dos incrementos locais. Não criar serviços/contas externas nem pedir segredos; não implementar replay sem POC, ML avançado ou CS2 sem autorização específica. Marque avanços parciais como tais.

### FASE 05A — entrega atual

O usuário confirmou a credencial administrativa; a conexão foi validada sem alterar `MIGRATION_DATABASE_URL`. Migrations aplicadas e verificadas no head `ed495da5e583`; `nqs_request` e `nqs_runtime` foram provisionados, com `DATABASE_URL` local apontando para o runtime restrito. A política/RLS foi conferida no banco: 17 tabelas `app_*` têm RLS/policies, 5 tabelas `demo_*` têm RLS; testes reais negaram acesso indevido e autopromoção. A sessão real foi aceita por `/api/v1/auth/me`, que carregou perfil PENDING/PLAYER; isso confirma a validação do JWT, JWKS, identidade do provedor e leitura pelo runtime restrito. O usuário reportou confirmação de e-mail e callback.

`AUTH_ENABLED=true` está somente no `.env` local, `DEMO_MODE=false`; `MIGRATION_DATABASE_URL` não foi alterada. API em `http://127.0.0.1:8000` e frontend responde em `http://127.0.0.1:5173`. `/api/v1/health` e `/api/v1/auth/config` responderam 200. CORS inclui os dois hosts locais. A API foi iniciada com `scripts/serve_local.py`, que reaplicou `alembic upgrade head` sem erro. O bootstrap CLI promoveu a conta verificada a APPROVED/ADMIN após autorização do usuário; role/status e auditoria foram verificados no banco.

**Data API/PostgREST:** ainda responde `503 PGRST002`. Busca de código em frontend/backend/testes não encontrou `/rest/v1`, `.from()` ou chamadas PostgREST. Supabase JS é usado para Auth; dados do produto passam pelo FastAPI e SQLAlchemy/PostgreSQL com papel restrito e RLS. Portanto, o erro Data API não bloqueia a arquitetura operacional atual e não é apenas um teste de segurança — não há uso no runtime nem nos testes encontrados. Só investigar se for adotado acesso direto à Data API.

**Data API/PostgREST:** ainda responde `503 PGRST002`. Busca de código em frontend/backend/testes não encontrou `/rest/v1`, `.from()` ou chamadas PostgREST. Supabase JS é usado para Auth; dados do produto passam pelo FastAPI e SQLAlchemy/PostgreSQL com papel restrito e RLS. Portanto, o erro não bloqueia a arquitetura operacional atual e não é apenas um teste de segurança — não há uso no runtime nem nos testes encontrados. Só investigar se for adotado acesso direto à Data API.

**Limites restantes:** o usuário confirmou o e-mail de cadastro e retorno pelo callback; configuração SMTP/recuperação de senha não foi testada separadamente. A resposta pública Auth não expõe Site URL/allowlist. O projeto Supabase estava identificado no Dashboard como branch `main / PRODUCTION`; migrations e papéis foram aplicados conforme autorização explícita. Não foram importados dados competitivos privados nem publicados dados.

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
| 08-17 | Incrementos parciais: detalhes básicos, draft/cobertura, combinações, sinergia/rivalidades, Elo, balanceamento, recordes e CSV/JSON; ver lacunas em `docs/phase-08-17-delivery.md` |

00A/01 (viabilidade/parser de replay) foram adiadas; fases independentes do Dota foram autorizadas individualmente. O recorte 05 **não** inclui adaptadores replay/API externa. Nada autoriza todas as fases futuras em conjunto.

FASE 05A concluída para o fluxo atual; Auth está ativo apenas no `.env` local, e a conta inicial foi aprovada como ADMIN. A demo permanece independente e não foi usada como dado real. Nenhuma partida privada foi importada. A Data API apresenta `PGRST002`, mas não há consumo PostgREST nos fontes/testes atuais; o app usa Supabase Auth e FastAPI/SQLAlchemy. Recuperação de senha não foi testada. Consulte `docs/phase-05a-delivery.md`.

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

Suíte combinada local SQLite/PostgreSQL embarcado: 99 testes passaram e 4 foram ignorados nas variantes SQLite que exigem privilégios PostgreSQL; cobertura total 92%. RLS/PostgreSQL local passou. A FASE 05A aplicou migrations no Supabase real, verificou RLS/runtime, aceitou uma sessão real via FastAPI e executou bootstrap ADMIN auditado. Data API remoto está indisponível, mas não é usado pela arquitetura atual. Recuperação de senha não foi testada. No incremento anterior, frontend: 21 Vitest, 12 Playwright, ESLint, build TypeScript/Vite e Prettier passaram.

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

Pendências: corrigir credencial PostgreSQL e então homologar migrations/papéis/RLS/integração Auth; validar SMTP real com ação manual do usuário; replay autorizado/parser 00A/01/14/15, Docker/PostgreSQL remoto, coleta externa, implantação/backup, base real para ML 19 e domínio CS2 20.

FASE 07 entregue. FASES 08–17 possuem incrementos locais parciais, descritos em `docs/phase-08-17-delivery.md`. Uma mudança de algoritmo exige novo run; somente ADMIN pode publicar um novo snapshot. Usuários aprovados veem o snapshot corrente sem consulta a cadastros atuais.

Elo/rankings, combinações/sinergias têm incrementos parciais locais nas fases 10–12. ML avançado e CS2 exigem autorização e dados adequados. Não resolver ausência de replay inventando extração ou simulando sucesso externo.

Ao terminar uma fase: atualizar README, CHANGELOG, ROADMAP e instruções quando necessário; registrar arquivos/banco/funcionalidades, testes realmente executados, limites e comandos; parar no limite autorizado.

## Texto para a primeira conversa

> Estou continuando o NQS+ Dota Stats. Leia AGENTS.md e docs/COPILOT-HANDOFF.md. FASES 05A–07 concluídas conforme documentado; 08–17 têm avanços parciais. Não iniciar fase nova sem autorização. Supabase Auth usa JWT real e runtime restrito; Data API `PGRST002` não é usada pelo app atual. Preserve segurança, isolamento demo/real e snapshots. Não crie serviços ou implemente ML avançado/CS2 sem autorização específica.
