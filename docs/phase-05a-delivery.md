# Entrega da FASE 05A — Supabase Auth e PostgreSQL

Data: 01/12/2026. A integração operacional solicitada foi concluída sem iniciar outra fase. O Dashboard identificava o branch ativo como `main / PRODUCTION`; não foi criado ambiente externo separado.

## Escopo concluído

- Conexão administrativa revalidada sem alterar `MIGRATION_DATABASE_URL`; Alembic aplicado e conferido no head `ed495da5e583`, sem operações pendentes em `alembic check`.
- Papéis restritos `nqs_request` e `nqs_runtime` preparados. A verificação final confirmou `DATABASE_URL` com login `nqs_runtime`, sem superuser, criação de banco/papéis, replicação, `BYPASSRLS`, associação a papel administrativo, propriedade de tabelas `app_*` ou privilégio CREATE no banco. `nqs_request` é `NOLOGIN`, sem superuser ou `BYPASSRLS`.
- RLS verificada no banco remoto: 17 tabelas `app_*` com políticas e 5 tabelas `demo_*` com RLS. Testes com runtime negaram leitura demo, escrita de catálogo e autopromoção. Teste transitório de autocadastro foi revertido; não foi mantido como fixture. Na checagem final, rotas privada e administrativa sem JWT responderam 401; isso complementa, mas não substitui, os testes RLS.
- `AUTH_ENABLED=true` somente no `.env` local e `DEMO_MODE=false`. A chave pública é servida pelo endpoint de configuração; nenhuma chave privada ou valor de ambiente foi registrado.
- Cadastro, confirmação de e-mail e retorno PKCE foram reportados como concluídos pelo usuário. A sessão real foi aceita por `/api/v1/auth/me`, que carregou perfil PENDING/PLAYER pelo PostgreSQL restrito.
- Após confirmação específica do usuário, o CLI `bootstrap-admin` promoveu a conta verificada a APPROVED/ADMIN. A role, status e registro de auditoria foram verificados sem exibir UUID ou e-mail.
- Na validação final, o banco confirmou uma única conta GM Sauer como APPROVED/ADMIN e o painel real carregou autenticado, mostrando as opções administrativas. Nenhuma mutação foi feita durante essa verificação.
- API local iniciada em `127.0.0.1:8000`; frontend existente em `127.0.0.1:5173` serviu o workspace. Health e configuração Auth responderam HTTP 200.

## Data API / PostgREST

`PGRST002` permanece como pendência não impeditiva. Busca nos fontes e testes não encontrou `/rest/v1`, chamadas `.from()` ou consumo PostgREST: o cliente Supabase é usado para Auth e os dados passam pelo FastAPI/SQLAlchemy/PostgreSQL. O estado do toggle Data API no Dashboard não foi confirmado. A resposta HTTP 503 não é evidência de segurança nem de que a API está desabilitada. Como a aplicação não depende dela, recomenda-se desativá-la se estiver habilitada; reavaliar apenas se o produto passar a consumir PostgREST.

## Validações e limites

- Alembic: `current` confirmou `ed495da5e583 (head)`; `check` detectou zero operações novas.
- Smoke tests locais: `/api/v1/health` e `/api/v1/auth/config` responderam 200; configuração reportou Auth ativo.
- Fluxo real: página recebeu perfil autenticado e mostrou estado pendente antes do bootstrap; e-mail/callback de cadastro confirmados pelo usuário. Na validação final, Supabase Auth aceitou a recuperação (HTTP 200), o usuário confirmou o recebimento e concluiu a redefinição; a tela autenticada mostrou “Senha atualizada”. Isso confirma a entrega e uso do e-mail de recuperação, sem expor endereço, link ou token. As configurações SMTP não foram auditadas diretamente.
- Banco após bootstrap: estado APPROVED/ADMIN e ação `ADMIN_BOOTSTRAP` presentes. Sem alteração em privilégios RLS para permitir a demonstração.
- Checagens finais: versão da API indicou `auth_available=true` e `demo_available=false`; rota demo retornou 404. Health, Auth config e frontend responderam HTTP 200. O painel atual não tem publicação oficial disponível.
- Suítes previamente executadas: 99 testes Python passaram e 4 foram ignorados nas variantes SQLite que exigem PostgreSQL; 21 Vitest e 12 Playwright passaram, com lint/build/formatação documentados nas entregas anteriores. Não foram repetidas nesta etapa, pois não houve alterações de código.
- `git diff --check` passou. Nenhuma senha, URL de conexão, token, UUID ou endereço de e-mail foi incluído nesta entrega.

## Limites e execução local

`MIGRATION_DATABASE_URL` não foi modificada. `.env` permanece local e ignorado pelo Git; a configuração local atual usa Auth real e demo desativada. Nenhuma conta Auth foi criada além da conta solicitada pelo usuário; os papéis de banco provisionados são somente os necessários ao runtime. Não foram importados dados competitivos, publicados snapshots ou alterados serviços fora do projeto autorizado.

O e-mail de confirmação/callback foi reportado pelo usuário; a recuperação foi concluída pelo usuário após o envio real do Supabase Auth. O endpoint público de configurações Auth não expõe Site URL/allowlist; o retorno funcionou na configuração usada, mas esses detalhes e parâmetros SMTP não foram inspecionados no Dashboard. O toggle da Data API continua não confirmado e `PGRST002` não foi usado como evidência de segurança. Não foram executados Docker/PostgreSQL 17, implantação, testes de carga ou novas suítes completas.

Para iniciar a API localmente, usar `.venv\Scripts\python.exe scripts\serve_local.py` na raiz. O frontend já pode estar ativo; verificar a porta antes de iniciar outra instância. Não avançar para outra fase sem nova autorização.
