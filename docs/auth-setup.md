# Contas e segurança — configuração local da FASE 03

Situação em 01/12/2026: FASE 05A homologada para a arquitetura atual. Migrations remotas no head `ed495da5e583`; `DATABASE_URL` usa `nqs_runtime`, sem privilégios administrativos, propriedade de tabelas `app_*` ou `BYPASSRLS`. RLS e negações foram verificadas no remoto. A conta GM Sauer está APPROVED/ADMIN por bootstrap CLI auditado, e o painel foi acessado após recuperação de senha bem-sucedida. `AUTH_ENABLED=true` está somente no `.env` local, com `DEMO_MODE=false`. O Supabase aceitou a recuperação, o usuário confirmou o recebimento e concluiu a redefinição; parâmetros SMTP não foram inspecionados diretamente.

Detalhamento, evidências e limites em [phase-05a-delivery.md](phase-05a-delivery.md).

**Validação concluída:** antes do bootstrap, a sessão real chegou a `/api/v1/auth/me` e carregou perfil PENDING/PLAYER. O fluxo validou JWT/JWKS, identidade confirmada no Supabase Auth e acesso ao PostgreSQL pelo runtime restrito. O bootstrap aprovado depois promoveu a conta a ADMIN.

**Limites restantes:** `PGRST002` é pendência não impeditiva; a busca no frontend/backend/testes não encontrou `/rest/v1`, `.from()` ou consumo PostgREST. O toggle da Data API no Dashboard não foi confirmado; HTTP 503 não prova segurança nem desativação. Recomenda-se desativá-la se estiver habilitada, pois o app não a usa. O fluxo de recuperação foi concluído com e-mail real; configurações SMTP e Site URL/allowlist não foram inspecionadas diretamente. Não enviar credenciais ao chat.

## Executar localmente

O ambiente local já está com autenticação habilitada. `scripts/serve_local.py` executa `alembic upgrade head` por conveniência de desenvolvimento e usa a conexão administrativa apenas para migrations; a aplicação usa a conexão restrita `DATABASE_URL`. As migrations estão no head, então a inicialização validada não aplicou mudanças novas. Não exibir nem alterar valores do `.env`.

No Prompt de Comando do Windows, a partir de qualquer pasta, iniciar o primeiro terminal:

```bat
cd /d "C:\Users\joao.sauer\Documents\X5gaita"
.venv\Scripts\python.exe scripts\serve_local.py
```

No segundo terminal:

```bat
cd /d "C:\Users\joao.sauer\Documents\X5gaita\frontend"
npm.cmd run dev
```

Abrir http://127.0.0.1:5173/#account. O formulário real de cadastro/login é exibido; não cria conta fictícia. A tela usa confirmação de e-mail e retorna ao host local que iniciou o fluxo. A API está no endereço `http://127.0.0.1:8000`; verificação de saúde: `/api/v1/health`. Se um servidor já estiver respondendo, não iniciar outra instância nem encerrar processo alheio.

No PowerShell, substituir `cd /d "..."` por `Set-Location "..."`. O lançador `serve_local.py` é exclusivo de desenvolvimento e aplica somente migrations incrementais, sem apagar dados. Sem `.env`, inicia a demo. Se existir configuração explícita, respeita-a; demo e contas reais não podem ser habilitadas juntas.

## O que já está implementado

Cliente oficial Supabase com PKCE, sessão persistente, renovação e detecção de retorno; formulários de cadastro, login, recuperação e alteração de senha; logout com revogação local do session_id; perfil com nome e avatar de iniciais/cor; contas PENDING/APPROVED/BLOCKED; papéis ADMIN/PLAYER; aprovação/bloqueio e decisões de vínculo pelo administrador.

O backend verifica assinatura RS256/ES256, issuer, audience, expiração, emissão, UUID do usuário e session_id. JWKS vem exclusivamente da URL derivada do projeto configurado, com cache e atualização limitada. Em seguida, consulta `/auth/v1/user` para conferir identidade e confirmação de e-mail. Os metadados editáveis do usuário não concedem permissões. Chamadas protegidas consultam status/papel/revogação no banco a cada requisição. Uma conta bloqueada ainda pode consultar o próprio status mínimo e encerrar a sessão, mas não acessa dados protegidos nem altera perfil/vínculo.

O cadastro não é aprovação. A conta web não se apropria de um jogador por e-mail, nickname ou Steam ID. Um vínculo exige solicitação e decisão administrativa, com unicidade no banco. Os jogadores da demonstração não participam desse fluxo. Cadastros competitivos completos pertencem à FASE 04; inicialmente a lista de jogadores reais fica vazia.

## Integração autorizada — estado e pendências

Auth público confirmou cadastro habilitado, confirmação de e-mail obrigatória e provedor Email habilitado; JWKS EC/ES256 foi carregado. Conexão SQL, migrations, papéis, testes SQL/runtime de RLS e JWT real via `/api/v1/auth/me` foram concluídos. O usuário confirmou cadastro, callback e recuperação de senha; o painel autenticado mostrou APPROVED/ADMIN após a redefinição. A entrega real do e-mail de recuperação foi confirmada pelo usuário. Não foi feita auditoria independente das configurações SMTP; Data API não é usada pelo app atual.

1. As configurações públicas confirmaram cadastro habilitado, confirmação de e-mail obrigatória e provedor Email habilitado. Confirmar no painel a senha mínima (a aplicação exige 12 caracteres) e demais políticas. Esta aplicação usa e-mail/senha, sem login anônimo.
2. Usar chaves de assinatura assimétricas suportadas (RS256/ES256) e a chave pública `sb_publishable_...`. Projetos com JWT legado HS256 ou somente chave `anon` legada precisam de adaptação/migração antes de usar esta implementação. Não configurar service_role ou `sb_secret_` no navegador.
3. CORS local permite `127.0.0.1:5173` e `localhost:5173`; Site URL/allowlist não são expostos pelo endpoint público e não foram inspecionados no Dashboard. O retorno PKCE de cadastro e recuperação foi concluído no navegador local.
4. Conexão PostgreSQL administrativa e runtime foram separadas; Alembic está no head `ed495da5e583`. `nqs_runtime` não é superuser, não tem `BYPASSRLS` ou propriedade de tabelas e usa o papel `nqs_request`.
5. `AUTH_ENABLED=true` está no `.env` local. API/frontend responderam; rota de config reporta Auth ativo. O estado do toggle Data API no Dashboard não foi confirmado. `PGRST002` é erro operacional, não evidência de segurança; a aplicação não consome PostgREST, então recomenda-se desativar a API caso esteja habilitada.
6. Cadastro, confirmação e callback reais foram confirmados. A sessão passou por `/api/v1/auth/me`; o bootstrap foi executado após autorização explícita e role/status/auditoria verificados. O fluxo de recuperação foi usado com sucesso pelo usuário; a tela confirmou “Senha atualizada”. Nenhum endpoint web promove administrador.

## Configuração de ambiente

`.env.example` contém nomes e placeholders sem segredos. O bloco abaixo é exemplo de configuração inicial; nesta máquina Auth já está habilitado localmente. Nunca substituir credenciais existentes por placeholders. Para um ambiente novo, configurar no `.env` local (ignorado no Git):

```dotenv
APP_ENV=development
DEMO_MODE=false
AUTH_ENABLED=false
DATABASE_URL=postgresql+psycopg://LOGIN_DE_APLICACAO:SENHA@HOST/BANCO?sslmode=require
MIGRATION_DATABASE_URL=postgresql+psycopg://LOGIN_DE_MIGRACAO:SENHA@HOST/BANCO?sslmode=require
DATABASE_REQUEST_ROLE=nqs_request
SUPABASE_URL=https://REFERENCIA_DO_PROJETO.supabase.co
SUPABASE_PUBLISHABLE_KEY=sb_publishable_SUBSTITUIR_LOCALMENTE
SUPABASE_JWT_AUDIENCE=authenticated
CORS_ORIGINS=["http://127.0.0.1:5173"]
```

São placeholders, não comandos para executar com esses valores. Codificar caracteres especiais de senha quando usados em uma URL de conexão. Em produção, fornecer somente a conexão de aplicação ao processo da API; a conexão administrativa pertence ao processo separado de migrations. O lançador local combina preparação e execução por conveniência de desenvolvimento, e não é comando de implantação.

O login de aplicação precisa ser criado pelo administrador do banco com uma senha definida fora do Git. Não use `postgres`, proprietário das tabelas ou papel com bypass RLS como conexão rotineira. A API recusa tais conexões nas rotas de contas fora de testes. O papel `nqs_request` é NOLOGIN e recebe apenas os privilégios das tabelas de conta, subordinados a RLS; nunca recebe as tabelas demo.

Somente para provisionar um ambiente novo, antes de habilitar Auth, aplicar Alembic e preparar o runtime:

```bat
.venv\Scripts\alembic.exe -c backend/alembic.ini upgrade head
.venv\Scripts\python.exe -m nqs_plus_dota_stats.account_admin grant-runtime --role nqs_request --create-role --login NOME_DO_LOGIN_DE_APLICACAO
```

O comando usa MIGRATION_DATABASE_URL para preparar o papel e conceder seu uso ao login de aplicação **já existente**. Não cria usuário Supabase, não cria login Windows e não recebe senha na linha de comando. O provedor deve permitir esse provisionamento; se não permitir, o administrador do banco precisa fornecer um papel equivalente, sem desativar os controles.

Nesta máquina o provisionamento já foi feito e `AUTH_ENABLED=true`; não repetir o grant sem necessidade. Em ambientes novos, habilitar Auth preservando `DEMO_MODE=false` e reiniciar a API. Dados públicos de conexão Auth são servidos por `/api/v1/auth/config`; senhas de banco e conexão de migration nunca são retornadas.

## Primeiro administrador

Depois de confirmar o e-mail, entrar e obter o UUID da própria conta:

```bat
.venv\Scripts\python.exe -m nqs_plus_dota_stats.account_admin bootstrap-admin UUID_DA_CONTA_CONFIRMADA
```

O comando exige perfil anteriormente provisionado por uma sessão verificada. Aprova a conta, define ADMIN e registra auditoria como operação local. Índice único parcial impede um segundo administrador; tentativas posteriores não sobrescrevem permissões. UUIDs são identificadores, não senhas, mas devem permanecer no ambiente privado. A interface administrativa permite aprovar/bloquear outros usuários e aprovar/recusar vínculos, sem autopromoção ou bloqueio do próprio administrador.

## Persistência e RLS

Migration `e201ecb98ae3` adiciona sete tabelas `app_*`: profiles, user_roles, players, account_links, link_requests, revoked_sessions e audit_logs. Contas não são semeadas a partir dos 14 jogadores demo. Perfil e jogador são entidades separadas; a verificação do provedor substitui a dependência de uma FK a `auth.users`, permitindo banco de aplicação separado.

No PostgreSQL, as tabelas têm RLS; PUBLIC/anon/authenticated não recebem acesso direto. O backend usa papel restrito, define claims verificadas somente durante a transação e recebe permissões de self-service/admin pelas tabelas protegidas. Funções auxiliares usam search_path fixo e referências qualificadas; o runtime não pode alterar funções/papéis nem editar auditoria. O fim da transação limpa role/claims antes de devolver a conexão ao pool. Contexto de requisição e credencial do banco são responsabilidade exclusiva do servidor, nunca do navegador.

Há rate limit em memória de 120 tentativas de autenticação por IP/minuto por processo, além dos limites próprios do Supabase. Não confiar em X-Forwarded-For enviado pelo cliente. Essa proteção inicial não substitui controle compartilhado se houver múltiplos workers futuramente.

Logout revoga o session_id da sessão atual no backend, solicita saída local ao provedor e limpa cache/armazenamento da aplicação. Outras sessões não são revogadas automaticamente. Em falha de rede, a interface informa quando a revogação remota não pôde ser confirmada. Tokens ficam no armazenamento gerenciado pelo SDK para persistência; isso exige prevenção de XSS e dispositivo confiável. Não há cookie de autenticação ambiente neste fluxo; as chamadas à API usam Bearer. Avatares nesta fase são iniciais/cores, sem upload de fotos ou bucket Storage.

Nginx preparado usa CSP e omite query strings do access log para não registrar códigos de retorno. Domínios Auth personalizados exigem ajustar a allowlist connect-src antes da implantação. O Docker/Nginx atualizado não foi executado nesta máquina.

## Testes locais

```bat
.venv\Scripts\python.exe scripts\test_postgres.py --cov=nqs_plus_dota_stats --cov-report=term-missing
```

O script inicia PostgreSQL embarcado 18.6 sob `.tmp`, sem serviço Windows, roda testes em SQLite e schemas PostgreSQL isolados e encerra o processo ao terminar. Mantém o diretório ignorado para reutilização, sem apagar dados de outros bancos. Testes criam usuários/roles **apenas no cluster de teste**, com identidades/chaves sintéticas; não fazem chamadas reais ao Supabase. `TEST_POSTGRES_URL` também pode indicar um banco exclusivamente de testes. Não usar banco de produção nessa variável.

Última execução local: **99 aprovados, 4 ignorados** (variantes SQLite dos testes PostgreSQL/RLS). Isso valida o PostgreSQL embarcado, não o banco hospedado do Supabase.

```bat
cd frontend
npm.cmd test
npm.cmd run test:e2e
```

Vitest usa respostas controladas do SDK para testar formulários e sessão. Playwright confere a tela sem configuração, a separação demo/contas e regressões da fundação em desktop/celular emulado, em portas de teste 5181/8011. Confirmação/callback de cadastro e recuperação reais foram concluídos pelo usuário; o fluxo de recuperação atualizou a senha. A Data API hospedada retorna `PGRST002`, mas não é usada pelo app e sua configuração de habilitação não foi confirmada.

## Referências oficiais

Atualização FASE 04: o painel ADMIN também inclui Cadastros do grupo e auditoria. Aplicar a migration nova e repetir grant-runtime em ambientes já configurados, conforme [phase-04-delivery.md](phase-04-delivery.md). O arquivamento é lógico e as partidas cadastradas são apenas metadados privados, sem publicação.

Atualização FASE 05: Importar partidas adiciona manual/Excel, prévia, confirmação e rollback. Aplicar a migration 7c4deb0c9a3c e repetir grant-runtime para incluir tabelas de importação e restrições UPDATE por coluna. Originais/entradas/payloads não recebem UPDATE no runtime. [Entrega, comandos e limites](phase-05-delivery.md). Importação confirmada continua privada e aguarda publicação na FASE 06.

[JWTs](https://supabase.com/docs/guides/auth/jwts), [chaves de assinatura](https://supabase.com/docs/guides/auth/signing-keys), [senhas e recuperação](https://supabase.com/docs/guides/auth/passwords), [sessões](https://supabase.com/docs/guides/auth/sessions), [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security) e [validação PyJWT](https://pyjwt.readthedocs.io/en/stable/usage.html). PostgreSQL embarcado de testes: [implementação e licenças](https://github.com/kainpl/embedded-postgres).
