# Contrato normalizado de partida — proposta 0.1.0

O documento abaixo continua sendo o contrato amplo de planejamento, sem parser implementado. A FASE 05 implementa o recorte executável Pydantic `import-0.1.0` em `backend/src/nqs_plus_dota_stats/import_schema.py`, para manual/Excel 5 × 5, sem eventos/séries temporais. Regras e limites em [phase-05-delivery.md](phase-05-delivery.md). Na FASE 01, reconciliar o contrato amplo e os adaptadores com essa definição e gerar JSON Schema a partir de Pydantic, evitando duas fontes executáveis divergentes.

## Envelope

| Campo | Tipo proposto | Semântica |
| --- | --- | --- |
| schema_version | string semver | `0.1.0`; mudança incompatível exige migração explícita |
| game | literal `dota2` | Namespace obrigatório |
| source | objeto | kind replay/opendota/steam/stratz/excel/manual; source_id local; acquired_at UTC; adapter_version; referência privada do payload |
| processing | objeto | run_id, processed_at UTC, parser_name/version nullable para fontes sem parser, parser_artifact_sha256, config_sha256 |
| artifacts | lista | SHA-256 de transporte e conteúdo, tamanho comprimido e descompactado, content_type; referências opacas, nunca caminhos locais públicos |
| match | objeto | external_ids por namespace; internal_id opcional antes de reconciliação; started_at UTC nullable; time_precision; duration_seconds; mode; lobby_type; patch/build; season_ref; result |
| teams | lista | side radiant/dire, participantes; sem identidade de equipe permanente |
| draft | objeto | picks e bans nullable; completeness para cada conjunto; ordem/fase/lado quando conhecidos |
| timeseries | lista ou null | Métrica, unidade, participant_ref/side, amostras de tempo e valor, resolução, cobertura |
| events | lista ou null | event_id, type, elapsed_seconds, phase, atores e payload tipado |
| quality | objeto | estado incomplete/valid_candidate/invalid; issues; cobertura por campo; provenance |
| is_synthetic | boolean obrigatório | false em dados reais; demonstração separada de produção |

`source_id`, `run_id` e IDs internos serão UUIDs. Match ID, SteamID64 e account_id trafegam como strings decimais validadas. `started_at` usa RFC3339 com timezone e é normalizado para UTC; não criar meia-noite quando a planilha trouxer só data. Preservar data local e precisão original em provenance. Horário sem fuso só é interpretado segundo configuração explícita America/Cuiaba, com regra registrada.

## Resultado e participantes

`result.status`: radiant_win, dire_win, draw, unknown ou abandoned. `winner_side`: radiant, dire ou null; draw/unknown/abandoned não recebem vencedor. Empate e abandono ficam fora do rating/ranking oficial até política expressamente aprovada. Dados incompletos continuam armazenáveis em staging.

Cada participante contém:

- `participant_ref` único no documento e `slot` 0..4 no lado;
- `identity`: player_id interno quando resolvido, steam_account_id e steam_id64 nullable, nickname observado; nunca vincular conta web por nickname;
- `hero`: hero_id válido no catálogo ou unresolved_ref preservado para revisão;
- `stats`: kills, deaths, assists, net_worth, gpm, xpm, last_hits, denies, level, hero_damage, tower_damage, hero_healing; inteiros não negativos ou null; unidades monetárias do jogo;
- `position` opcional 1..5 com origem declared/derived e metodologia; não deduzir posição por net worth final;
- `items`: inventário com slot e item_id, nullable quando desconhecido. A versão de patch define slots e neutral items.

Para elegibilidade básica, exigir dez identidades competitivas distintas resolvidas, cinco por lado, herói de cada jogador, resultado vencedor conhecido, K/D/A e net worth final conhecidos, duração válida e identificador externo ou identidade alternativa revisada. Horário confiável ou ordem administrativa validada é requisito adicional do rating cronológico. Não substituir identidade ausente por jogador fictício.

## Ausência, cobertura e proveniência

null = desconhecido/não extraído; zero = observado como zero. Lista vazia significa observação completa de nenhum elemento; lista null significa desconhecimento. `completeness`: complete/partial/unavailable/not_applicable. Bans ausentes são null/unavailable e não entram no denominador de Ban Rate. Picks inferidos das participações têm origem `derived`, não reconstituem a ordem do draft.

Cada issue: code estável, severity error/warning/info, path JSON Pointer e mensagem sem segredos. Cada entrada de provenance: path, source_id, extraction_mode direct/derived/manual, raw_field quando aplicável, transformation_version, observed_at e justificativa. Fonte conflitante mantém observação original; o valor consolidado inclui resolution_id.

Séries pós-início usam `0 <= elapsed_seconds <= duration_seconds`; pré-jogo usa fase explícita e tempo negativo. Não inferir curvas, wards, posição ou team fights do placar final. Métricas derivadas recebem algoritmo e versão. Net worth em amostra temporal não é necessariamente o valor final; registrar instante efetivo e não renomear silenciosamente.

## Exemplo deliberadamente incompleto

Este envelope é **sintético, estrutural e inválido para publicação**; não representa partida, replay ou resultado obtido. Evita inventar dez jogadores para preencher um exemplo.

```json
{
  "schema_version": "0.1.0",
  "game": "dota2",
  "is_synthetic": true,
  "source": {"kind": "manual", "adapter_version": "planning-only"},
  "match": {
    "external_ids": [],
    "started_at": null,
    "time_precision": "unknown",
    "duration_seconds": null,
    "result": {"status": "unknown", "winner_side": null}
  },
  "teams": [],
  "draft": {
    "picks": null,
    "bans": null,
    "picks_completeness": "unavailable",
    "bans_completeness": "unavailable"
  },
  "timeseries": null,
  "events": null,
  "quality": {
    "state": "incomplete",
    "issues": [{"code": "MISSING_PARTICIPANTS", "severity": "error", "path": "/teams", "message": "Exemplo de contrato sem participantes."}]
  }
}
```

Envelope completo deverá incluir os metadados obrigatórios definidos na tabela; o exemplo mostra apenas semântica de ausência. Testes futuros incluem tipos estritos (bool não é contador), IDs decimais, valores negativos, duplicidades, equipes cruzadas, draft inconsistente e séries fora do tempo.
