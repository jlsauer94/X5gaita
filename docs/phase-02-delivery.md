# Entrega da FASE 02 — fundação web local

Data: 01/12/2026, America/Cuiaba. O usuário autorizou ajustar a sequência e antecipar exclusivamente a fundação web, preservando a pendência das FASES 00A/01. Implementação local entregue; homologação operacional PostgreSQL/Compose/Supabase permanece pendente. Não houve avanço para a FASE 03.

## Escopo implementado

- Backend Python 3.12/FastAPI/Pydantic com configuração explícita, health/version, OpenAPI de desenvolvimento e endpoint exclusivo de demonstração.
- Persistência SQLAlchemy 2 com Alembic como única autoridade do schema. SQLite permite executar agora sem instalar servidor de banco; PostgreSQL/psycopg e Compose foram preparados.
- Gerador reproduzível com seed 424242 e versão 1.0.0: 14 jogadores fictícios, 100 partidas completas 5x5, 1.000 participações, 24 heróis de referência, draft coerente e séries de patrimônio claramente sintéticas. Kills de um lado correspondem às deaths do outro; inclui zero deaths, alias e bans ausentes como null.
- Seed explícito, transacional e idempotente; nunca substitui dataset divergente. Dados persistem entre reinicializações. Nenhum replay ou dado privado foi usado.
- React/TypeScript/Vite, Tailwind, primitivas locais no padrão shadcn/ui/Radix, Lucide, TanStack Query/Table. Tema escuro NQS+, menu recolhível/móvel, busca por jogador/alias, ordenação, filtros, paginação, perfil básico, placar em diálogo, catálogo parcial de heróis, estados de loading/erro/vazio e recuperação sem inventar dados.
- Visão geral de demonstração com contagens, destaques por vitórias, duração das partidas e heróis mais escolhidos. São prévias de métricas básicas em Python; não implementam o motor oficial, Elo, sinergia ou publicação de fases futuras. Plotly e visualizações analíticas avançadas ficam para suas fases; a fundação usa barras CSS sobre durações sintéticas.

## Arquivos e organização

`backend/src/nqs_plus_dota_stats/`: configuração, engine, cinco modelos demo, schemas de resposta, gerador, resumos básicos, repositório, API e CLI. `backend/migrations/`: env e revision `44bfe68c0ad1`. `backend/tests/`: integridade do dataset, banco, isolamento por ambiente e API. `backend/pyproject.toml` fixa dependências diretas; `requirements.lock` fixa o ambiente resolvido.

`frontend/src/`: app, estilos, tipos, formatadores/API, componentes e testes. Manifests, lock npm, Vite, TypeScript, ESLint, Prettier e Playwright foram adicionados. `scripts/serve_demo.py` prepara e serve a demo local. Dockerfiles, Nginx, Compose, .dockerignore e `.github/workflows/checks.yml` preparam execução alternativa e CI.

README, CHANGELOG, ROADMAP, AGENTS, .gitignore e .env.example atualizados. Adicionados este relatório, `docs/development.md` e `supabase/README.md`. Documentação da FASE 00 foi preservada como registro histórico; descrições de “ainda não implementado” nela refletem aquela data.

## Banco

Migration inicial cria `demo_datasets`, `demo_players`, `demo_heroes`, `demo_matches` e `demo_participations`, mais a tabela de controle Alembic. FK e índices por dataset/participante/herói/partida/data, unicidade de jogador e herói na partida, slot único por lado e checks de contadores, lado, slot, duração, vencedor e marca sintética. O gerador/testes garantem dez participantes e cinco por lado; não existe trigger que imponha essa cardinalidade para escritas manuais no banco demo.

Datas de partidas demo são strings RFC3339 em UTC para serialização idêntica entre SQLite/PostgreSQL; apresentação usa America/Cuiaba. O modelo competitivo oficial e suas revisões/snapshots não foram criados. No PostgreSQL a migration prepara RLS sem políticas de leitura pública e revoga acesso de PUBLIC/anon/authenticated; isso não é teste efetivo de RLS.

## Validações executadas

| Verificação | Resultado efetivo |
| --- | --- |
| Pytest com migration e banco SQLite temporário | **13 aprovados** |
| Cobertura Python | **95%** das 337 instruções; CLI não coberta pela suíte, mas seed foi executado localmente |
| Ruff / formatação Python | Aprovados após correções |
| Mypy strict | Aprovado, nove arquivos fonte |
| Alembic upgrade e seed local | Executados, 14/100/1.000 registros gerados |
| Alembic check | Nenhuma operação de upgrade nova detectada |
| pip check | Nenhuma dependência incompatível detectada |
| Vitest | **Três aprovados**: formatação, timezone, ausência de dados e fronteira demo |
| Playwright / Edge | **Quatro aprovados**, dois fluxos em desktop e emulação móvel |
| Fluxos E2E | Busca por alias, perfil, ordenação em ambos os sentidos, vencedor/jogador, paginação, detalhes com dez participações, Escape, filtro de heróis e erro/retry |
| TypeScript + build Vite | Aprovados |
| ESLint | Aprovado |
| Prettier | Aprovado em todos os arquivos fonte/configuração selecionados |
| Documentação e manifests | 16 documentos e 17 links locais revisados; TOML/JSON válidos |
| SQL PostgreSQL offline | DDL gerado com Alembic, incluindo cinco comandos de habilitação RLS; sem conexão com servidor |
| Inspeção visual | Screenshots desktop e móvel examinadas |
| npm audit na instalação | Zero vulnerabilidades reportadas naquele momento; não é garantia futura |
| PostgreSQL / RLS efetiva / Docker / Supabase remoto | **Não executados**, infraestrutura não disponível |
| Workflow GitHub Actions | Criado, **não executado remotamente** |

Na primeira execução o sandbox bloqueou temporários/subprocessos; instalações e testes foram concluídos com escalonamento aprovado automaticamente, mantendo dependências locais. Falhas intermediárias reais foram corrigidas: imports/tipagem/formatação, API principal da TanStack Table incompatível com a versão inicialmente resolvida e referências instáveis que causavam re-renderização da tabela. O teste de ordenação foi ajustado ao comportamento numérico descendente inicial e passou a verificar também a alternância para ascendente. Não houve testes funcionais de aquisição de dados ou Auth.

## Desempenho

Build Vite observado nesta máquina: aproximadamente 407 kB de JavaScript (125 kB gzip) e 32 kB de CSS (8 kB gzip). A suíte Python foi observada em cerca de 2,6 s e as rodadas E2E em aproximadamente 10 s. São medições de ferramentas/dataset de 100 partidas, não benchmarks da plataforma. Parsing, importação real, banco PostgreSQL, 1.000/5.000/10.000 partidas e latência sob carga não foram medidos.

## Segurança e limites

Demo só existe quando APP_ENV é development/test **e** DEMO_MODE=true; produção com demo ativa falha antes de iniciar. Não há endpoint HTTP de seed/mutação. Lançador e Vite vinculam loopback; Compose só publica web no loopback. Respostas API não são cacheadas; CORS é restritivo, erros de SQL são sanitizados, e logs próprios são estruturados sem URL/senhas. Health/version são públicos sem dados privados.

Esta versão **não tem autenticação**. Não inserir dados privados, não expor os servidores de desenvolvimento na rede e não interpretar o rótulo visual “Plataforma privada” como controle de acesso já implementado. O navegador não recebe credenciais de banco ou serviço. Contas, sessões, JWT, RLS de usuários reais, administração e Storage privado pertencem à FASE 03. Não foram criados serviços externos nem publicada a aplicação.

## Decisões e pendências

SQLite foi adotado exclusivamente como caminho local de demonstração por falta de PostgreSQL/Docker, preservando SQLAlchemy/Alembic/psycopg e infraestrutura proposta. Não substitui a homologação do banco alvo. Supabase está documentado como destino futuro de desenvolvimento, sem conta criada ou credencial solicitada. O contrato demo não consolida o contrato de aquisição nem capacidades do Clarity/APIs. A TanStack Table está fixada na API v8 usada pela implementação; versões diretas e transitivas estão registradas.

Não implementados: publicação oficial, motor estatístico completo, Elo, autenticação, importações, coletores, dados avançados reais, ML e CS2. Fixtures de conflitos/duplicidade/incompletos mais abrangentes serão adicionadas com os respectivos fluxos de importação; não foram misturadas às 100 partidas válidas da demo.

## Execução e próxima fase

Os comandos exatos de instalação, execução, testes e Compose estão em [development.md](development.md). Na máquina atual, iniciar `.venv\Scripts\python.exe scripts\serve_demo.py` na raiz e `npm.cmd run dev` em `frontend`, em terminais separados; abrir http://127.0.0.1:5173.

Próxima fase proposta: **03 — autenticação e segurança**, após autorização explícita. Validar PostgreSQL/Supabase em ambiente autorizado antes de declarar o aceite integral do banco alvo. FASES 00A e 01 continuam pendentes, sem bloquear a exploração da demonstração local. Parar nesta entrega.
