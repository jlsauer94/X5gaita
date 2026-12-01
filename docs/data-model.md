# Modelo relacional preliminar

Proposta lógica; **nenhuma tabela, migration, índice ou constraint foi criada no banco**. PostgreSQL/Supabase, Alembic como única fonte de DDL, políticas RLS e funções. UUIDs internos; IDs externos e SteamID64 trafegam como strings decimais em JSON para evitar perda de precisão no JavaScript. No banco, bigint quando o domínio comportar ou numeric/text com validação.

```mermaid
erDiagram
  AUTH_USERS ||--|| PROFILES : possui
  PROFILES ||--o{ PLAYER_ACCOUNT_LINKS : solicita_vinculo
  PLAYERS ||--o{ PLAYER_ACCOUNT_LINKS : vinculado
  PLAYERS ||--o{ PLAYER_STEAM_ACCOUNTS : identifica
  PLAYERS ||--o{ PLAYER_ALIASES : possui
  GAMES ||--o{ MATCHES : organiza
  MATCHES ||--o{ MATCH_REVISIONS : preserva
  MATCH_REVISIONS ||--|{ MATCH_TEAMS : possui
  MATCH_TEAMS ||--|{ MATCH_PLAYERS : possui
  PLAYERS ||--o{ MATCH_PLAYERS : participa
  HEROES ||--o{ MATCH_PLAYERS : escolhido
  MATCH_REVISIONS ||--o{ MATCH_DRAFTS : registra
  MATCHES ||--o{ MATCH_SOURCES : reconcilia
  IMPORT_BATCHES ||--o{ MATCH_SOURCES : origina
  MATCH_SOURCES ||--o{ FIELD_OBSERVATIONS : comprova
  REPLAY_FILES ||--o{ REPLAY_PROCESSING_RUNS : processado
  ANALYSIS_RUNS ||--o{ ANALYSIS_INPUTS : fixa_revisoes
  MATCH_REVISIONS ||--o{ ANALYSIS_INPUTS : usada
  ANALYSIS_RUNS ||--o{ PUBLICATION_VERSIONS : publica
  PUBLICATION_VERSIONS ||--o{ PUBLISHED_STATISTICS : contem
```

Cardinalidade 2 equipes / 5 jogadores será validada no banco e domínio; Mermaid representa somente relacionamentos, não esses números exatos.

## Núcleo e constraints propostas

| Entidade | Campos e regras principais |
| --- | --- |
| profiles | user_id FK auth.users; status PENDING/APPROVED/BLOCKED; preferências separadas dos privilégios |
| user_roles | user_id FK; role ADMIN/PLAYER; mutação administrativa controlada; índice único parcial permite só um ADMIN inicial |
| player_account_links / account_link_requests | user_id, player_id, status, approved_by; no máximo um vínculo ativo por jogador/usuário inicialmente; sem autoaprovação |
| players / player_steam_accounts / player_aliases | Identidade interna separada da conta web; Steam account único no namespace; aliases não necessariamente únicos globalmente, com origem e validade |
| games / heroes / hero_aliases / items / patches / seasons | Catálogos por jogo; `(game_id, external_id)` único; temporada com intervalo válido; política de rating versionada |
| matches | id interno, game_id, current_revision_id, chronology_order persistido; identidade estável |
| match_external_ids | match_id, provider, external_id; UNIQUE(game_id, provider, external_id); impede colisão entre namespaces |
| match_revisions | match_id, revision_no, started_at timestamptz nullable em staging, duration_seconds, winner_side, mode, patch, season, status, created_by; UNIQUE(match_id, revision_no) |
| match_teams | revision_id, side radiant/dire; UNIQUE(revision_id, side) |
| match_players | revision_id, team_id, player_id, slot 0..4, hero_id, K/D/A/NW e métricas opcionais; UNIQUE(revision_id,player_id), UNIQUE(team_id,slot); FK composta garante equipe da mesma revisão |
| match_drafts | revision_id, type PICK/BAN, hero_id, side nullable, order e phase nullable, source_id; ordem única quando conhecida; draft não duplica contagem de picks dos jogadores |
| match_player_items | participation_id, inventory_slot, item_id, source_id; índice único por slot; catálogo e esquema de slots definidos por patch |
| match_sources / field_observations | origem, payload_ref, hashes, schema/parser version; caminho de campo e valor original, cobertura; append-only |
| import_batches / import_files / import_errors / import_conflicts | autor, estado, idempotency_key, revisão de destino e resolução; impedir confirmação com conflito impeditivo |
| replay_files / replay_parser_versions / replay_processing_runs | hashes de transporte/conteúdo, tamanho, referência privada; versão/hash de binário, config_hash, estado e métricas; tentativas preservadas |
| jobs / analysis_runs / analysis_inputs | estado, lease, heartbeat, versões e hash de entrada; inputs imutáveis por execução |
| publication_versions / current_publications | run_id validado, published_by e data; uma linha corrente por jogo; versão anterior para compare-and-swap |
| published_statistics / publication_match_snapshots | PK inclui publication_id e entidade; resultados e dimensões exibidas congelados; proibir UPDATE após publicação |
| audit_logs / backup_history | ator, ação, antes/depois sem segredos, horário UTC, versão, resultado e correlação; acesso administrativo |

Valores conhecidos de K/D/A/NW e demais contadores devem ser >=0; null significa desconhecido. Duração conhecida >0. Revisão incompleta pode existir no staging, mas só se torna elegível após validação de exatamente dez participantes distintos, duas equipes, cinco por lado, heróis e resultado coerentes com o modo. CHECK não conta linhas de outras tabelas: usar função de promoção transacional e constraint trigger diferível na fase de implementação. Unicidade de herói e exclusão pick/ban dependem das regras do modo, não de constraint universal incorreta.

## Crescimento controlado

Séries temporais por minuto: PK `(revision_id, participation_id, metric, elapsed_seconds)`, tempo relativo ao início e unidade documentada. Pré-jogo negativo deve ter fase explícita; não misturar com tempo pós-início. Eventos relevantes em tabela com chave idempotente e tipo; arquivos compactados privados para maior resolução, caso justificada. Não persistir todos os ticks indiscriminadamente.

Combinações: `player_combinations` com game_id, size 2..5 e chave canônica de IDs ordenados; `combination_members` e `combination_occurrences` com unicidade por revisão/equipe/combinação. Agregados, sinergia, matchups, ratings e histórico pertencem a analysis_run/publication. Amostras não são independentes só por gerarem muitas combinações.

Conquistas, modelos preditivos, espacial e coletor terão tabelas específicas apenas quando suas fases forem autorizadas. Agregações simples podem ser views sobre snapshots; materialização somente quando medições justificarem. Evitar tabelas repetidas de estatísticas deriváveis.

Índices previstos: partidas por `(game_id, started_at, chronology_order)` nas revisões elegíveis; participações por jogador/herói; fontes por match e hash; jobs por `(status,next_attempt_at)`; snapshots por `(publication_id, entity_id)`; auditoria por data/entidade. Reavaliar com planos de execução e benchmarks, sem indexar JSON indiscriminadamente.
