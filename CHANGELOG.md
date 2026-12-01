# Changelog

## FASE 05A — integração Supabase concluída — 2026-12-01

- Autorizada a integração com o projeto Supabase existente. Verificações somente de leitura confirmaram Auth público acessível, cadastro habilitado, confirmação de e-mail obrigatória, provedor Email habilitado e JWKS EC ES256.
- Migrations aplicadas e verificadas no head `ed495da5e583`; papéis restritos provisionados e `DATABASE_URL` local configurada para runtime. `MIGRATION_DATABASE_URL` não foi alterada. RLS no banco e negação de acessos indevidos foram verificadas.
- `AUTH_ENABLED=true` somente no `.env` local, `DEMO_MODE=false`. API local e frontend existente respondem em 8000/5173; `/api/v1/health` e `/api/v1/auth/config` retornam 200.
- O usuário reportou cadastro, confirmação de e-mail e callback. A sessão real foi aceita por `/api/v1/auth/me`; bootstrap CLI aprovou a conta como ADMIN e a auditoria foi conferida. Na verificação final, o banco confirmou APPROVED/ADMIN e o painel autenticado foi carregado.
- Migrations remotas permanecem em `ed495da5e583`. A checagem final confirmou que `DATABASE_URL` usa `nqs_runtime` sem privilégios administrativos, propriedade de tabelas oficiais ou `BYPASSRLS`; `nqs_request` é `NOLOGIN`. RLS já homologada em 17 tabelas `app_*` e 5 `demo_*`, com negações documentadas.
- Recuperação de senha enviada pelo Supabase Auth foi recebida e concluída pelo usuário; a interface confirmou a senha atualizada. Entrega de e-mail real confirmada pelo fluxo; parâmetros SMTP não foram auditados diretamente.
- `PGRST002` permanece pendência não impeditiva: não há consumo PostgREST no app e o toggle Data API não foi confirmado. HTTP 503 não é evidência de segurança; recomenda-se desativar a Data API se estiver habilitada e continuar sem uso.
- Checagens locais finais: health/Auth/frontend 200, rota demo 404 e rotas privada/administrativa sem JWT 401. Nenhuma publicação oficial estava disponível. Suítes completas não foram repetidas por se tratar de documentação e verificações operacionais direcionadas.
- `.env` permanece ignorado e não rastreado; verificações anteriores não encontraram padrões de alta confiança de credenciais no histórico.
- Suíte local isolada com PostgreSQL embarcado/RLS: 99 aprovados e 4 ignorados em variantes SQLite. Alembic compilado offline: 23 CREATE TABLE, 26 ALTER TABLE, 44 policies, 4 funções e nenhuma operação de DROP/TRUNCATE/DELETE no upgrade.

## 0.1.0 — fases locais 08–17 — 2026-12-01

- Incremento local: páginas publicadas de ranking, combinações, sinergia/confrontos e balanceamento; detalhes de participantes e cobertura pick/ban/contest ampliados.
- Balanço limitado a 126 divisões únicas, rejeita duplicatas e IDs fora do snapshot. Versões avançadas entram no digest para execução idempotente gerar novo run após mudança de algoritmo.
- Sinergia compara WR individual sem o aliado, exibindo cada amostra. Export CSV neutraliza nomes iniciados por prefixos de fórmula.
- CSV/JSON autenticados da publicação atual. Avanço parcial; replay/Collector, ML, hospedagem e CS2 não estão homologados.

## 0.1.0 — dashboard sobre publicações — 2026-12-01

- FASE 07 autorizada e entregue localmente: visão geral, jogadores/perfis, partidas e heróis consumem somente o snapshot publicado.
- Indicadores, filtros por partida mínima/vencedor/busca, perfis básicos, histórico paginado e gráficos simples seguem cadastros históricos da publicação.
- Estados loading, vazio e erro não usam dados sintéticos; ausência de publicação mostra configuração pendente.
- Demo continua isolada e só aparece em ambiente configurado para demonstração; conta aprovada sem demo recebe o dashboard real.
- Testes Vitest 19/19, Playwright 12/12, ESLint, build e Prettier passaram nesta entrega.

## Documentação de transição — 2026-12-01

- Guia de continuidade para Copilot/Fusion, instruções de projeto e especificação original preservada localmente. Nenhuma fase nova iniciada nem comportamento de aplicação alterado.

## 0.1.0 — motor estatístico e snapshots — 2026-12-01

- FASE 06 autorizada: fórmulas básicas `basic-1.0.0`, cobertura, Wilson e execuções reproduzíveis/idempotentes.
- Snapshots incluem partidas normalizadas, cadastros históricos, ordem cronológica e resultados; consultas não usam cadastros atuais.
- Publicação/restauração ADMIN com justificativa, comparação do ponteiro e lock compartilhado; entradas alteradas impedem publicação antiga.
- Migration ed495da5e583, RLS e grants sem UPDATE/DELETE em runs/publicações; lotes publicados bloqueiam rollback.
- Painel em Minha conta e testes de fórmulas, falha, concorrência, histórico, permissões e interface. Na época desta entrega da FASE 06, a integração Supabase real permanecia pendente.

## 0.1.0 — importação manual e Excel — 2026-12-01

- Recorte sem Dota da FASE 05 autorizado: contrato Pydantic 5 × 5 e fontes manual/Excel, isolados da demonstração e de publicações futuras.
- Template PARTIDAS/JOGADORES/DRAFT, inspeção, mapeamento de aba única, aliases/Steam, UTC e cobertura explícita sem inventar dados ausentes.
- Prévia privada, confirmação com revalidação/revisão/digest, duplicatas e conflitos sem sobrescrita; possíveis duplicatas exigem reconhecimento e motivo.
- Originais com SHA-256 e download administrativo; histórico, auditoria transacional e rollback sem exclusão física.
- Migration 7c4deb0c9a3c, RLS e grants por coluna; lock compartilhado com cadastros e unicidade de partidas ativas.
- Limites XLSX/ZIP/linhas/células, XML protegido, rejeição de fórmulas/macros/vínculos externos; dependências fixadas no ambiente local.
- Testes SQLite/PostgreSQL, concorrência, interface desktop/celular e benchmark sintético; detalhes em `docs/phase-05-delivery.md`. Supabase, replay e APIs externas continuam pendentes.

## 0.1.0 — cadastros administrativos — 2026-12-01

- FASE 04 iniciada a pedido do usuário: jogadores, heróis, aliases, contas Steam e metadados privados de partidas.
- API e painel ADMIN com busca/paginação, criação, edição e arquivamento; nenhuma exclusão física ou publicação.
- Revisão obrigatória em edições, conflitos retornam 409 e auditoria transacional com valores anteriores/novos.
- Migration d0d32a34443d com quatro tabelas, FKs/unicidade e RLS administrativo; grants incrementais explícitos.
- Aliases normalizados sem vinculação automática, Steam Account ID único e validado, datas de rascunho exigem fuso quando informadas.
- Testes SQLite/PostgreSQL, UI com respostas controladas e regressões da fundação; Supabase real continua não configurado.

## 0.1.0 — contas e segurança local — 2026-12-01

- FASE 03 autorizada; usuário escolheu configuração local sem projeto Supabase existente.
- Cliente oficial Supabase com PKCE, sessão persistente, renovação e formulários de cadastro/login/recuperação/troca de senha; configuração ausente exibida sem login simulado.
- JWT RS256/ES256, JWKS com cache/rotação limitada, validação de claims e consulta da identidade/confirmação no provedor; rate limit e respostas sem segredos.
- Perfis PENDING/APPROVED/BLOCKED, ADMIN único, aprovação/bloqueio, edição de nome/avatar de iniciais e vínculo competitivo mediante aprovação; auditoria e revogação de session_id no logout.
- Migration `e201ecb98ae3` com sete tabelas de contas e políticas RLS; conexão de aplicação restrita separada de migrations/bootstrap; privilégios e bootstrap em CLI explícita.
- PostgreSQL 18.6 embarcado executado para testes reais de RLS, negação de autopromoção, isolamento e conexão sem superuser; nenhum serviço Windows instalado.
- Servidores E2E isolados em 5181/8011, preservando instâncias do usuário; demonstração mantida independente das contas.
- Documentação e ambiente de ativação preparados; nenhuma conta/e-mail real, Supabase remoto, implantação ou fase seguinte executada.

## 0.1.0 — fundação web local — 2026-12-01

- Antecipação da FASE 02 autorizada, mantendo 00A/01 pendentes e fonte de aquisição provisória.
- API FastAPI com health/version e endpoint de demonstração bloqueado por padrão e em produção.
- SQLAlchemy 2 e migration Alembic inicial com cinco tabelas exclusivas de demo, constraints e índices; PostgreSQL inclui RLS sem políticas de acesso público.
- Gerador com seed fixa: 14 jogadores fictícios, 100 partidas 5x5, 1.000 participações, 24 heróis, draft e séries sintéticas.
- Interface React/TypeScript/Vite com tema NQS+, navegação responsiva, busca de jogador/alias, tabela ordenável, filtros, paginação e placar de demonstração.
- Dependências locais fixadas, locks Python/npm, Compose PostgreSQL e workflow CI preparados; instruções Windows/Linux e preparação Supabase.
- Testes locais: 13 Python aprovados (95% de cobertura), três Vitest e quatro Playwright desktop/mobile aprovados; build, ESLint, Ruff, Mypy e Alembic check aprovados.
- PostgreSQL, Docker e Supabase remoto não executados neste ambiente. Nenhuma integração real, autenticação, publicação externa ou dado privado adicionado.

## 0.1.0 — planejamento — 2026-11-30

- Inspeção do diretório vazio e inventário das ferramentas disponíveis.
- Pesquisa preliminar de Clarity, Manta, OpenDota, Steam e STRATZ, com evidências e lacunas registradas.
- Propostas de arquitetura modular, modelo relacional, contrato normalizado e reconciliação.
- Estratégias de autenticação, autorização, publicação atômica, backup e armazenamento privado.
- Plano de POC, riscos e critérios de aceite para as fases 00 a 20.
- Nenhuma implementação funcional ou compatibilidade de replay declarada. FASE 00A não iniciada.
