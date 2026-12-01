# Fases locais 08-17 - avanço parcial sem aquisição externa

Incrementos executáveis localmente, autorizados em 01/12/2026, sobre snapshots publicados. **As fases não estão integralmente concluídas** conforme os critérios do `ROADMAP.md`.

## Implementado

- FASE 08: detalhes básicos visíveis no dashboard: participantes, lados, heróis, K/D/A, patrimônio e totais por time. Sem eventos/itens/linha temporal.
- FASE 09: tabela de heróis inclui picks, bans, contest e denominadores elegíveis; não oferece ainda toda análise de ordem/hero pool do draft.
- FASE 10: combinações de 2–5 jogadores com amostra, WR, Wilson, filtro de tamanho e amostra mínima.
- FASE 11: pares aliados, cada WR individual sem o aliado com sua amostra, ganho observado e rivalidades direcionais. Não há visualização em grafo nem bootstrap por sessão.
- FASE 12: Elo 1500, K=32, escala=400, histórico por partida e rating atual por jogador.
- FASE 13: balanceamento de dez jogadores, rating ausente inicializado pelo parâmetro Elo 1500; avalia 126 divisões distintas, sem restrições adicionais de papel/equipe.
- FASE 16: recordes por partidas, vitórias, sequência e kills máximas; sem temporadas, achievements persistidos ou regras MVP.
- FASE 17: exportação autenticada CSV/JSON da publicação atual; sem XLSX/PDF nem exportação de filtros.

As funções estão versionadas como `dota-advanced-1.0.0`, Elo `elo-1.0.0`, balanceamento `balance-1.0.0` e gamificação `gamification-1.0.0`. As versões fazem parte do digest das entradas para alterações futuras não reutilizarem silenciosamente runs anteriores. O motor básico permanece `basic-1.0.0`.

O dashboard de contas aprovadas expõe ranking Elo, composições, sinergia/confrontos e um simulador de balanceamento. A interface da demo não apresenta esses resultados como oficiais; análises avançadas exigem uma nova execução e publicação ADMIN. Snapshots anteriores permanecem imutáveis.

## Limitações

- Replay/API externa e Collector não têm cliente local homologado.
- Coordenadas, wards, objetivos e team fights exigem campos do replay: não são inferidos.
- Temporadas não possuem cadastro ativo nesta etapa.
- Conquistas são recordes descritivos; não há regras persistidas de temporadas, MVP ou badges oficiais.
- ML não foi treinado sem base real suficiente, divisão cronológica e pré-processamento validado.
- CS2 não foi implementado; o domínio deve permanecer separado.
- O balanceador minimiza diferença média de Elo, não estima probabilidades e não otimiza restrições de posições.
- Novos campos aparecem quando o ADMIN processa e publica uma execução gerada pela versão atual; publicação antiga não é recalculada automaticamente.

## Pendências externas

- Replay autorizado e compatível com o parser.
- Clarity/Manta fixados e POC de Source 2.
- Supabase real, contas/e-mails/callbacks e Data API hospedada.
- Docker/PostgreSQL remoto homologado.
- Credenciais Steam/OpenDota/STRATZ, se for usar coleta oficial.
- Implantação, backup externo e política operacional autorizada.
- Base real suficiente para ML avançado e métricas fora da amostra.

## Validações locais deste incremento

- Backend: 55 testes aprovados e 4 ignorados por exigirem privilégios PostgreSQL; Ruff, Mypy strict e `alembic check` aprovados.
- Frontend: 21 testes Vitest, ESLint, build TypeScript/Vite e Prettier aprovados.
- Playwright: 12 testes desktop/mobile aprovados.
- Alembic não recebeu migration nesta parte.

Nenhum serviço remoto, replay privado ou banco real foi acessado.
