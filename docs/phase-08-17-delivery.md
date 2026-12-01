# Fases locais 08-17 - avanço sem aquisição externa

Entregue localmente em 01/12/2026 sobre snapshots publicados.

## Implementado

- FASE 08: detalhes básicos de partidas visíveis no dashboard, com participantes, lados e heróis históricos.
- FASE 09: tabela de heróis preserva picks, bans, contest e suas coberturas elegíveis.
- FASE 10: combinações de 2–5 jogadores com amostra, WR e Wilson no snapshot.
- FASE 11: pares aliados, ganho contra amostras sem o aliado e rivalidades direcionais.
- FASE 12: Elo 1500, K=32, escala=400, histórico por partida e rating atual por jogador.
- FASE 13: balanceamento local exato de dez jogadores em divisões de 5×5.
- FASE 16: recordes por partidas, vitórias, sequência e kills máximas registrados no snapshot.
- FASE 17: exportação autenticada CSV/JSON da publicação atual.

As funções avançadas estão versionadas separadamente como `dota-advanced-1.0.0`, Elo `elo-1.0.0`, balanceamento `balance-1.0.0` e gamificação `gamification-1.0.0`.

## Limitações

- Replay/API externa e Collector não têm cliente local homologado.
- Coordenadas, wards, objetivos e team fights exigem campos do replay: não são inferidos.
- Temporadas não possuem cadastro ativo nesta etapa.
- Conquistas são recordes descritivos; não há regras persistidas de temporadas, MVP ou badges oficiais.
- ML não foi treinado sem base real suficiente, divisão cronológica e pré-processamento validado.
- CS2 não foi implementado; o domínio deve permanecer separado.

## Pendências externas

- Replay autorizado e compatível com o parser.
- Clarity/Manta fixados e POC de Source 2.
- Supabase real, contas/e-mails/callbacks e Data API hospedada.
- Docker/PostgreSQL remoto homologado.
- Credenciais Steam/OpenDota/STRATZ, se for usar coleta oficial.
- Implantação, backup externo e política operacional autorizada.
- Base real suficiente para ML avançado e métricas fora da amostra.
