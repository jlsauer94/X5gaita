# Arquitetura preliminar e decisões

Status: proposta da FASE 00, 30/11/2026. Sem implementação. A decisão sobre a fonte principal permanece aberta até a FASE 00A.

## Componentes

Monólito modular Python: API FastAPI, domínio, adaptadores de fontes, reconciliação, análises e publicação. Um processo worker do mesmo projeto consome jobs persistidos em PostgreSQL; evitar Redis, broker e microsserviços inicialmente. O processo de parser é isolado por necessidade de segurança e tecnologia, sem expor serviço Java público. Frontend React estático consome a API; Supabase fornece Auth e PostgreSQL.

```mermaid
flowchart LR
  U[Jogador ou administrador] --> UI[React / TypeScript]
  UI --> AUTH[Supabase Auth]
  UI --> API[FastAPI /api/v1]
  API --> ACL[JWT + status + permissões]
  ACL --> DB[(PostgreSQL + RLS)]
  ADMIN[Administrador] --> LOCAL[Replay local autorizado]
  LOCAL --> PARSER[Processo isolado Clarity candidato]
  PARSER --> JSON[Contrato normalizado]
  EXT[APIs / Excel / cadastro manual] --> ADAPTER[Adaptadores Python]
  ADAPTER --> JSON
  JSON --> STAGE[Staging / validação / reconciliação]
  STAGE --> API
  DB --> WORKER[Worker Python + fila persistente]
  WORKER --> SNAP[Snapshot imutável validado]
  SNAP --> PUB[Ponteiro de publicação atômico]
  PUB --> DB
  API --> VIEW[Consultas da publicação]
  COL[Coletor Windows futuro] --> STAGE
```

## Fronteiras e stack

- `data_sources`: Replay, OpenDota, Steam, STRATZ, Excel e Manual implementam o mesmo protocolo conceitual `normalize(input) -> NormalizedMatch + ValidationReport`. Nenhum cálculo conhece formato de origem.
- `domain`: identidades, partidas revisionadas, permissões, importações e versões. `games/dota2` contém métricas e validações específicas; compartilhar somente abstrações neutras com futura expansão, sem implementar CS2.
- `analytics`: funções Python puras, fórmulas versionadas, rating cronológico e indicadores de cobertura. NumPy/Pandas/SciPy conforme necessidade; ML, NetworkX e PyArrow entram só nas fases apropriadas.
- `processing`: jobs, retries, leases e cancelamento; `publications`: criação e troca de snapshot; `repositories`: SQLAlchemy 2.
- Frontend futuro: React, TypeScript, Vite, Tailwind, shadcn/ui, Lucide, Plotly e TanStack Query/Table; tema e acessibilidade do mestre V2.0. Não gerar interface nesta fase.
- SQLAlchemy 2 e Alembic controlam schema, índices, funções e RLS. Diretório Supabase futuro concentra configuração, sem segunda fonte de migrations.

## Ingestão e reconciliação

1. Registrar lote, autor e origem; preservar payload original e hashes, sem publicar.
2. Separar SHA-256 do arquivo recebido e SHA-256 do DEM descompactado. Mesmo conteúdo com compressões diferentes pode compartilhar identidade de conteúdo.
3. Deduplicar arquivo por hash e execução por `(content_hash, parser_version, schema_version, config_hash)`. Reprocessamento explícito gera nova execução rastreável.
4. Resolver identidade forte por `(game, provider, external_match_id)`; validar também jogadores, lados e data para detectar Match ID informado incorretamente.
5. Sem ID, gerar candidatos por jogadores canônicos, heróis, lados, data/hora e duração. Janela inicial proposta de ±10 minutos, configurável e validada na POC; data sem horário não recebe horário inventado. Fingerprint é indício, não chave de unicidade nem autorização para mesclar.
6. Alias resolve somente após aprovação; nickname igual não é identidade. IDs de Steam ausentes não viram zero.
7. Valores divergentes criam conflitos com caminho de campo, ambas as fontes, valores e resolução administrativa. Sem prioridade automática entre fontes antes da POC. Correção explícita gera revisão; não altera originais.
8. Prévia mostra erros, advertências e cobertura. Confirmação administrativa importa em transação. Rollback do lote cria revisão compensatória auditada e exige reprocessamento quando afeta histórico; não apaga publicação ativa.

## Processamento

Estados do fluxo: RECEBIDO → EXTRAINDO → VALIDADO → IMPORTADO → PROCESSANDO → PROCESSADO → PUBLICADO. A validação inicial antes da importação não elimina a validação analítica posterior. ERRO e CANCELADO são estados terminais por tentativa; nova tentativa preserva anterior.

Uma transação curta reserva job com lock e lease; o worker registra heartbeat, tentativas e próxima execução. Parsing ocorre fora da transação. Retry limitado com backoff/jitter para erros transitórios; erro de esquema ou replay incompatível exige correção, não loop infinito. Estado, progresso e logs estruturados têm correlation_id. Recuperar jobs de lease vencido de forma idempotente. Locks por conjunto de dados impedem importação/reprocessamento concorrente incompatível.

Execução analítica fixa revisões de entrada, engine_version, schema_version, fórmula/configuração, seed quando aplicável e hash do dataset. Ordem do Elo: `started_at UTC`, depois `chronology_order` persistido e único. Sem horário confiável, revisão administrativa da ordem antes de rating oficial. Alterar partida antiga invalida resultados dependentes e exige reprocessamento determinístico.

## Publicação consistente

Cada `analysis_run` produz um snapshot completo com partidas, participações, identidades exibidas, heróis, rankings, ratings, combinações, conquistas e coberturas. Uma publicação aponta para as revisões exatas usadas. Consultas nunca completam snapshot antigo com dados competitivos mutáveis atuais.

Validar contagens, vínculos, ausência de conflitos impeditivos, checksums e completude; em seguida, transação bloqueia a linha de publicação atual do jogo, verifica a versão anterior esperada e troca o ponteiro para o run validado. Falha mantém o ponteiro anterior. Snapshot preparado não é visível aos jogadores. Rollback troca ponteiro para publicação válida preservada e gera auditoria.

Toda resposta/filtro/exportação usa `publication_id`; telas com várias consultas fixam essa versão durante a navegação para evitar mistura quando o administrador publica. Cache inclui publicação e filtros. Usuário bloqueado não recebe dados do cache. Primeira publicação ausente produz estado vazio, sem fallback para staging.

## API futura

Prefixo `/api/v1`; somente health e version públicos, sem dados privados. Rotas de leitura exigem PLAYER aprovado ou ADMIN. Rotas `/admin/*` exigem ADMIN ativo. Simulação e gerador de times não escrevem estatísticas oficiais. Rotas de coletor aceitam exclusivamente staging e consulta do próprio job.

Paginação limitada, ordenação por allowlist, filtros validados, consultas parametrizadas, erros sem caminhos locais e OpenAPI. HTTPX com timeout, cache e retries limitados; 429 respeita Retry-After, 401/403 não são contornados. Só executar consultas para IDs fornecidos e autorizados. Limites concretos serão fixados com documentação e medições.

## Decisões reversíveis e pendências

Monólito e job em PostgreSQL simplificam operação do grupo pequeno. Snapshot completo prioriza consistência e rollback; custo será medido. Processamento local do replay é preferência econômica a validar, não escolha consolidada. Não há hospedagem, plano pago ou limite de desempenho escolhido. ML avançado e CS2 permanecem fora do escopo.
