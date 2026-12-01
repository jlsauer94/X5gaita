# Desenvolvimento local — FASE 02

Atualização FASE 03: a fundação foi preservada, e as instruções atuais de contas estão em [auth-setup.md](auth-setup.md). PostgreSQL embarcado 18.6 foi executado para validar migrations/RLS; Supabase remoto e Docker continuam não homologados. Para iniciar a versão atual, preferir `scripts/serve_local.py`. Os detalhes abaixo registram a base da FASE 02; os testes E2E atuais usam portas 5181/8011 e não reutilizam os servidores do usuário.

Ambiente validado em 01/12/2026: Windows, Python 3.12.10, Node 24.18.0, npm 11.16.0, SQLite e Edge em desktop/celular emulado. PostgreSQL/Compose/Supabase preparados, sem execução local. Nenhuma instalação global é necessária. Todos os dados desta versão são fictícios.

## Instalação limpa no Windows

PowerShell na raiz `C:\Users\joao.sauer\Documents\X5gaita`:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .\backend
Set-Location .\frontend
npm.cmd ci
Set-Location ..
```

Os arquivos de lock fixam as versões resolvidas nesta entrega. O lock Python inclui ferramentas de desenvolvimento e build; não usa pacotes globais. `npm ci` preserva o package-lock e suas verificações de integridade. Não atualizar dependências automaticamente durante reprodução. Políticas do Windows/sandbox podem restringir temporários e subprocessos: não tratar isso como resultado de teste funcional e não desabilitar proteções do computador.

## Iniciar em dois terminais

Primeiro terminal, na raiz:

```powershell
.\.venv\Scripts\python.exe .\scripts\serve_demo.py
```

O lançador carrega `.env` se houver, define modo local de demonstração somente quando não existir configuração explícita, aplica migrations e faz seed idempotente. Recusa modo de produção ou demo desativada antes de migrar/semear. Usa SQLite por padrão e serve apenas `127.0.0.1:8000`. Não sobrescreve seed com hash de gerador divergente nem dataset incompleto; exige revisão explícita nesses casos. O seed não é rota HTTP e não importa dados reais.

Segundo terminal, também a partir da raiz:

```powershell
Set-Location .\frontend
npm.cmd run dev
```

Abrir http://127.0.0.1:5173. Vite encaminha `/api` à API local, sem fallback de dados no navegador. Documentação de desenvolvimento: http://127.0.0.1:8000/docs. Encerrar ambos com `Ctrl+C`. Portas ocupadas geram erro; não encerrar processos de terceiros.

O `.env` é opcional. Se copiar `.env.example`, a demonstração ficará desativada até configurar APP_ENV=development e DEMO_MODE=true. Não inserir segredos reais para experimentar o modo local. Não executar a demo contra banco de produção.

## Comandos individuais do backend

Na raiz:

```powershell
$env:APP_ENV = 'development'
$env:DEMO_MODE = 'true'
$env:DATABASE_URL = 'sqlite:///./nqs-demo.sqlite3'
.\.venv\Scripts\alembic.exe -c .\backend\alembic.ini upgrade head
.\.venv\Scripts\python.exe -m nqs_plus_dota_stats.cli
.\.venv\Scripts\python.exe -m uvicorn nqs_plus_dota_stats.main:app --host 127.0.0.1 --port 8000
```

`/api/v1/health` é liveness, não uma verificação de conexão com o banco. `/api/v1/version` informa versão e disponibilidade da demo. `/api/v1/demo/dataset` retorna somente o dataset sintético quando habilitado. Ausência de seed retorna 404; falha de banco/migration retorna 503 sanitizado. Não há rotas competitivas reais nem administrativas. Em produção a demo e a documentação interativa não são expostas; tentar ativar demo em produção impede a inicialização.

## Verificações

Na raiz:

```powershell
.\.venv\Scripts\ruff.exe check backend scripts
.\.venv\Scripts\ruff.exe format --check backend scripts
.\.venv\Scripts\mypy.exe --config-file backend/pyproject.toml backend/src/nqs_plus_dota_stats
.\.venv\Scripts\pytest.exe -c backend/pyproject.toml backend/tests --cov=nqs_plus_dota_stats --cov-report=term-missing
.\.venv\Scripts\alembic.exe -c backend/alembic.ini check
.\.venv\Scripts\python.exe -m pip check
```

Para `alembic check`, usar o mesmo DATABASE_URL previamente migrado; não aponta automaticamente para o banco usado nos testes. Pytest cria bancos temporários independentes e aplica a migration real, sem usar `create_all`. Se `TEST_POSTGRES_URL` estiver definido para banco **exclusivo de testes**, repete os testes de banco em schemas PostgreSQL temporários criados e removidos pela fixture. Não definir essa variável com um banco de produção.

No frontend:

```powershell
Set-Location .\frontend
npm.cmd run lint
npm.cmd test
npm.cmd run build
npm.cmd run format:check
npm.cmd run test:e2e
```

Playwright usa o Edge já instalado no Windows, com duas dimensões de viewport e emulação móvel Chromium; não é teste em aparelho físico nem em Safari. Inicia e encerra servidores próprios nas portas 5181/8011, sem reutilizar instâncias do usuário. Logs, traces e screenshots ficam em `frontend/test-results`, ignorados no Git. O workflow Linux instala Chromium para os testes, sem depender do Edge. O workflow foi preparado, mas não executado remotamente.

## Linux

Mesma sequência com Python 3.12 e Node compatível, substituindo `.venv\Scripts\python.exe` por `.venv/bin/python` e os demais executáveis por `.venv/bin/<nome>`. Usar `npm` em vez de `npm.cmd`. Para Playwright sem Edge, usar `CI=true npm run test:e2e` depois de `npx playwright install chromium`. A implementação foi validada neste Windows; execução Linux ainda não homologada.

## PostgreSQL e Docker Compose

Docker não foi encontrado no ambiente de entrega. Configuração preparada, **não executada**:

```powershell
docker compose up --build
```

Abrir http://127.0.0.1:8080. Compose cria PostgreSQL 17 isolado, backend e frontend Nginx. Só a porta web é publicada, vinculada ao loopback. Credenciais literais do Compose são exclusivas desse banco de desenvolvimento descartável; não são credenciais Supabase e não devem ser reutilizadas. O volume mantém a demo entre reinicializações.

```powershell
docker compose down
```

Não usar `down -v` como procedimento rotineiro, pois remove o volume. RLS e migrations foram testados no PostgreSQL embarcado 18.6; Compose/PostgreSQL 17 continuam não executados. O backend demo do Compose usa o proprietário do banco descartável; contas reais exigem conexão runtime restrita separada, conforme [auth-setup.md](auth-setup.md). Detalhes de Supabase em [supabase/README.md](../supabase/README.md).

`npm run preview` serve somente o build estático e não inclui a API/proxy de desenvolvimento. Para uma prévia completa, usar Vite dev com a API ou o Compose; não interpretar uma página estática sem API como instalação funcional.

## Fontes técnicas consultadas

Estrutura de [FastAPI](https://fastapi.tiangolo.com/tutorial/bigger-applications/), modelos [SQLAlchemy 2](https://docs.sqlalchemy.org/en/20/orm/quickstart.html), migrations [Alembic](https://alembic.sqlalchemy.org/en/latest/tutorial.html), build [Vite](https://vite.dev/guide/) e instalação [Tailwind/Vite](https://tailwindcss.com/docs/installation/using-vite). Versões efetivas ficam nos manifests e locks, sem assumir que exemplos de outras versões sejam intercambiáveis.
