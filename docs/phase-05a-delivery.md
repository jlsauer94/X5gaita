# Entrega da FASE 05A — Supabase Auth e PostgreSQL

Data: 01/12/2026. A integração operacional solicitada foi concluída sem iniciar outra fase. O Dashboard identificava o branch ativo como `main / PRODUCTION`; não foi criado ambiente externo separado.

## Escopo concluído

- Conexão administrativa revalidada sem alterar `MIGRATION_DATABASE_URL`; Alembic aplicado e conferido no head `ed495da5e583`, sem operações pendentes em `alembic check`.
- Papéis restritos `nqs_request` e `nqs_runtime` preparados. `DATABASE_URL` local usa o login runtime; ele não é superuser, owner das tabelas ou `BYPASSRLS`.
- RLS verificada no banco remoto: 17 tabelas `app_*` com políticas e 5 tabelas `demo_*` com RLS. Testes com runtime negaram leitura demo, escrita de catálogo e autopromoção. Teste transitório de autocadastro foi revertido; não foi mantido como fixture.
- `AUTH_ENABLED=true` somente no `.env` local e `DEMO_MODE=false`. A chave pública é servida pelo endpoint de configuração; nenhuma chave privada ou valor de ambiente foi registrado.
- Cadastro, confirmação de e-mail e retorno PKCE foram reportados como concluídos pelo usuário. A sessão real foi aceita por `/api/v1/auth/me`, que carregou perfil PENDING/PLAYER pelo PostgreSQL restrito.
- Após confirmação específica do usuário, o CLI `bootstrap-admin` promoveu a conta verificada a APPROVED/ADMIN. A role, status e registro de auditoria foram verificados sem exibir UUID ou e-mail.
- API local iniciada em `127.0.0.1:8000`; frontend existente em `127.0.0.1:5173` serviu o workspace. Health e configuração Auth responderam HTTP 200.

## Data API / PostgREST

O endpoint continua retornando `503 PGRST002`; o usuário também reportou ocorrências nos logs. Busca nos fontes e testes não encontrou `/rest/v1`, chamadas `.from()` ou consumo PostgREST. O cliente Supabase no frontend é usado para Auth; operações de dados passam pelo FastAPI e SQLAlchemy/PostgreSQL. Portanto, PostgREST não é requisito operacional nem é usado apenas pelos testes de segurança. O erro fica fora do escopo de bloqueio; corrigir antes de adotar acesso direto à Data API.

## Validações e limites

- Alembic: `current` confirmou `ed495da5e583 (head)`; `check` detectou zero operações novas.
- Smoke tests locais: `/api/v1/health` e `/api/v1/auth/config` responderam 200; configuração reportou Auth ativo.
- Fluxo real: página recebeu perfil autenticado e mostrou estado pendente antes do bootstrap; e-mail/callback confirmados pelo usuário. A entrega real do e-mail de cadastro foi testada; recuperação de senha e configuração SMTP não foram verificadas separadamente.
- Banco após bootstrap: estado APPROVED/ADMIN e ação `ADMIN_BOOTSTRAP` presentes. Sem alteração em privilégios RLS para permitir a demonstração.
- Suítes previamente executadas: 99 testes Python passaram e 4 foram ignorados nas variantes SQLite que exigem PostgreSQL; 21 Vitest e 12 Playwright passaram, com lint/build/formatação documentados nas entregas anteriores. Não foram repetidas nesta etapa, pois não houve alterações de código.
- `git diff --check` passou. Nenhuma senha, URL de conexão, token, UUID ou endereço de e-mail foi incluído nesta entrega.

## Limites e execução local

`MIGRATION_DATABASE_URL` não foi modificada. `.env` permanece local e ignorado pelo Git; a configuração local atual usa Auth real e demo desativada. Nenhuma conta Auth foi criada além da conta solicitada pelo usuário; os papéis de banco provisionados são somente os necessários ao runtime. Não foram importados dados competitivos, publicados snapshots ou alterados serviços fora do projeto autorizado.

O e-mail de confirmação e callback foram reportados pelo usuário. O endpoint público de configurações Auth não expõe Site URL/allowlist; o retorno funcionou na configuração usada, mas detalhes do painel não foram inspecionados. Teste de recuperação e teste independente de SMTP continuam opcionais. Não foram executados Docker/PostgreSQL 17, implantação, testes de Data API ou testes de carga.

Para iniciar a API localmente, usar `.venv\Scripts\python.exe scripts\serve_local.py` na raiz. O frontend já pode estar ativo; verificar a porta antes de iniciar outra instância. Não avançar para outra fase sem nova autorização.
