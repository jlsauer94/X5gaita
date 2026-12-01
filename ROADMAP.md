# Roadmap e critérios de aceite

Atualização 01/12/2026: FASES 06 e 07 implementadas localmente. Há incrementos parciais para 08–13 e 16–17; não considerar essas fases integralmente concluídas. FASE 05A homologada para a arquitetura atual: migrations Supabase no head `ed495da5e583`, runtime restrito/RLS/JWT e painel ADMIN verificados; bootstrap auditado. Recuperação real por e-mail foi recebida e concluída pelo usuário; parâmetros SMTP não foram inspecionados. `PGRST002` não é impeditivo, pois o app não usa Data API; o toggle não foi confirmado e HTTP 503 não prova segurança. Entrega em [phase-05a-delivery.md](docs/phase-05a-delivery.md).

Toda fase depende de autorização explícita; finalizar uma fase não autoriza a próxima. Em 01/12/2026 o usuário autorizou incrementalmente 02, 03, 04, o recorte manual/Excel de 05 e a integração 05A com projeto Supabase existente. FASE 00 documentada; implementações locais validadas em SQLite, PostgreSQL embarcado 18.6 e navegador. A FASE 05A foi concluída conforme o escopo operacional atual; Data API não é dependência. Docker/PostgreSQL 17 ainda não executados.

| Fase | Escopo | Critério verificável para entrega |
| --- | --- | --- |
| 00 | Planejamento e arquitetura | Inventário, pesquisa com fontes e limitações, diagramas, modelo, contrato, estratégias, riscos e plano de POC revisados; documentação sem sobrescrever arquivos |
| 00A | Viabilidade de replay privado | Arquivo autorizado; versão fixada; dez jogadores e dados mínimos conferidos; APIs comparadas quando acessíveis; cobertura/recursos documentados; decisão de fonte sem generalizar suporte |
| 01 | Replay Parser | Adaptador selecionado produz contrato validado; inválidos/truncados/incompatíveis, bz2, limites, timeout, duplicidade e reprocessamento testados; sem dependência da API web |
| 02 | Fundação web | FastAPI/React/PostgreSQL/Supabase de desenvolvimento, migrations únicas, tema responsivo e Docker documentado; build e smoke tests; 14 jogadores/100 partidas/1.000 participações sintéticas reproduzíveis e isoladas |
| 03 | Auth e segurança | Cadastro/login/recuperação/aprovação/bloqueio/vínculo; um ADMIN inicial; testes JWT/RLS/Data API/Storage negam acesso indevido e autopromoção |
| 04 | Cadastros e administração | CRUD administrativo de jogadores/heróis/aliases/partidas/usuários com validação e auditoria; PLAYER não altera dados oficiais |
| 05 | Importação híbrida | Replay/API/Excel/manual convergem ao contrato; prévia/mapeamento/aliases, conflitos e duplicidade sem perda; confirmação e rollback transacionais testados; template Excel de três abas |
| 05A | Integração Auth/Supabase | Migrations Alembic e papéis restritos; RLS/negações; Auth/JWT/PKCE/e-mail/callback homologados; conta ADMIN inicial preparada sem bypass. Data API só se houver uso direto pelo produto |
| 06 | Motor estatístico | Fórmulas/denominadores e cobertura testados; runs reproduzíveis, snapshot completo, falha preserva publicação e concorrência/rollback verificados |
| 07 | Dashboard e jogadores | Indicadores, filtros, perfis/histórico e gráficos refletem somente publicação; estados vazio/erro/loading e navegação móvel testados |
| 08 | Detalhes das partidas | Placar e itens conferíveis, séries/eventos só quando cobertos; unidades/tempo/patch explícitos; sem inferência temporal do placar |
| 09 | Heróis e draft | Picks/bans/contest/hero pool por universo elegível; cobertura e ordem quando conhecidas; ausência de bans não vira zero |
| 10 | Composições | 26 combinações/equipe, 52/partida, canonicalização e amostra; rankings/ganho/Wilson validados e comparador por tamanho |
| 11 | Sinergia e rivalidades | Matriz de aliados simétrica e confrontos direcionais coerentes; grafo/filtros consultam partidas; ganho acompanhado das amostras e limitações |
| 12 | Elo e rankings | Inicial 1500/K32/escala400; atualização simultânea e ordem persistida; edição/exclusão antiga recalcula histórico; replay do mesmo dataset é idempotente |
| 13 | Simulador e times | Elo com incerteza; 126 divisões ou 252 orientações conforme modelo; restrições respeitadas/inviabilidade explícita; nenhuma escrita oficial |
| 14 | Replay Collector | Watcher configurável, estabilidade do download, SQLite persistente/retry/reinício, token limitado/revogável e envio idempotente; processamento requer aprovação oficial separada |
| 15 | Análises avançadas | Somente campos extraídos e validados; coordenadas/mapa/patch conferidos; wards/objetivos/team fights com metodologia e cobertura documentadas |
| 16 | Gamificação | Recordes, empates, conquistas idempotentes com regra versionada; temporadas preservam histórico; MVP só com metodologia aprovada |
| 17 | Exportações | Excel/CSV/PDF/imagens/HTML refletem filtros e publication_id; respeitam privacidade e permissões; totais conferidos |
| 18 | Auditoria e hospedagem | Revisão de segurança/integração, benchmarks progressivos, backup e restore isolado comprovados; preços atuais avaliados; implantação externa somente autorizada |
| 19 | ML avançado | Autorização e base suficientes; validação cronológica sem leakage e comparação com Elo/50%, métricas e calibração fora da amostra |
| 20 | CS2 | Autorização específica; desenho separado de métricas Dota, reaproveitando apenas domínio comum; nenhuma implementação nesta etapa |

## Status dos incrementos locais 08–17

Há código e testes para detalhes básicos, métricas de draft, combinações, ganho observado de duplas, Elo, balanceamento, recordes e exportação JSON/CSV. A interface possui páginas de ranking, composições, sinergia/confrontos e balanceamento quando há conta aprovada e publicação. Isso é avanço parcial: 08 não tem eventos/itens/linha temporal; 09 não cobre toda navegação/ordem do draft; 10/11 não têm análise robusta/por sessão nem revisão estatística; 12 não persiste histórico como tabela independente nem invalida resultados históricos por edição; 13 ainda não tem restrições/configuração, somente otimização por rating; 16 não tem temporadas ou regras de conquista; 17 não inclui XLSX/PDF nem exportação de filtros. Fases 14/15 não começaram por dependerem de replay/parser.

## Atualização da FASE 04 — 01/12/2026

O pedido “próxima etapa” após a entrega de 03 autorizou 04. Implementados cadastros administrativos de jogadores, heróis, aliases, contas Steam e rascunhos privados de partidas; edição/arquivamento com revisão e auditoria antes/depois. Usuários continuam gerenciados por aprovação, bloqueio e vínculos da FASE 03. Validação local SQLite/PostgreSQL e UI controlada, sem Supabase real. Partidas completas/estatísticas, importação e publicação permanecem pendentes. Entrega em `docs/phase-04-delivery.md`.

O pedido seguinte autorizou o recorte manual/Excel de 05, descrito abaixo. A ativação da área real ficou condicionada à integração operacional registrada na FASE 05A.

## Atualização da FASE 05 — 01/12/2026

Entregues contrato executável `import-0.1.0`, cadastro manual, XLSX de três abas ou aba única mapeada, aliases/Steam, prévia, detecção conservadora de duplicatas/conflitos, confirmação revalidada e rollback auditado. Originais preservados, alterações concorrentes protegidas e dados ausentes mantidos como null. Testes e limites em `docs/phase-05-delivery.md`.

**Entrega parcial em relação à fase híbrida completa:** adaptadores replay/API externa continuam pendentes de viabilidade e contrato das fases 00A/01. Não foram simulados nem homologados. Partidas confirmadas ficam privadas e aguardam o motor; não há publicação ou ranking real.

As fases 06–07 foram concluídas; não iniciar nova fase. A FASE 05A foi concluída para a arquitetura operacional atual, com limites registrados abaixo.

## Atualização da FASE 05A — 01/12/2026

Migrations aplicadas/verificadas no head `ed495da5e583`; `nqs_request`/`nqs_runtime` configurados, com `DATABASE_URL` de runtime separada da conexão administrativa. RLS foi conferida no banco e testes reais negaram leituras/escritas indevidas e autopromoção. `AUTH_ENABLED=true` somente no `.env` local, `DEMO_MODE=false`; API e frontend respondem localmente.

**Entrega homologada para a arquitetura atual:** o usuário reportou cadastro, confirmação e callback; sessão real, conta APPROVED/ADMIN, bootstrap auditado e painel autenticado foram verificados. Migrations estão no head; runtime restrito e RLS remotos negaram acessos indevidos conforme a entrega. Recuperação por e-mail real foi concluída pelo usuário; parâmetros SMTP e Site URL/allowlist não foram inspecionados diretamente. `PGRST002` é não impeditivo; a Data API não é usada e seu toggle não foi confirmado.

## Dependências e bloqueios

A sequência original segue o mestre V2.0, com a antecipação da FASE 02 autorizada em 01/12/2026. A fonte definitiva continua dependendo de 00A. A fundação usa contrato **exclusivo de demonstração**, separado do contrato de aquisição ainda provisório, sem consolidar parser ou fonte. Publicações oficiais e snapshots serão implementados no motor; Elo e rankings avançados na FASE 12. A prévia da fundação oferece apenas métricas básicas de demonstração, sem simular um motor oficial ou autenticação pronta.

Contas, cadastros e importação manual/Excel têm implementação/testes locais. Migrations/RLS foram verificadas no Supabase autorizado; a conta humana foi confirmada e preparada como ADMIN por bootstrap auditado. A integração operacional está descrita em `docs/auth-setup.md` e `docs/phase-05a-delivery.md`. FASES 06–07 foram entregues; 00A/01 e integração real de 14/15 continuam pendentes. A antecipação não autoriza automaticamente todas as fases independentes do jogo.

JDK 21 e replay autorizado são dependências imediatas da POC Clarity. Ausência de Go só impede execução Manta, não pesquisa. Ausência de Docker não bloqueia documentação. Hospedagem e preços ficam para suas fases autorizadas. Antes de iniciar a FASE 08, concluir análise/viabilidade das FASES 00A e 01 com replay privado autorizado, conforme `docs/replay-poc.md`.

## Qualidade transversal

Ao concluir cada fase com código: testes pertinentes, Ruff/Mypy para Python e lint/test/build de frontend quando existir; registrar resultados executados e limitações, sem declarar aprovação de checks ausentes. Testes de segurança, domínio e concorrência verificam comportamento, não apenas espelham implementação.

Dataset sintético futuro: seed fixa, 14 jogadores fictícios, 100 partidas válidas, 1.000 participações, times variáveis, draft coerente e séries explicitamente sintéticas. Casos de erro separados do conjunto válido: zero deaths, amostra pequena, combinações repetidas, aliases, duplicidade, incompletos, bans ausentes, conflito de fontes, revisão antiga, empate e falha de job. Não inserir fixtures inválidas como partidas oficiais.

Benchmarks futuros em 100/1.000/5.000/10.000 partidas: parsing/importação/validação/análise/publicação/API, pico de memória, tamanho de banco/arquivos e configuração. Aumento progressivo conforme recursos disponíveis, sem garantia antecipada.

## Matriz de rastreabilidade do mestre V2.0

| Seções do mestre | Planejamento / fase responsável |
| --- | --- |
| 1–4: contexto, identidade, stack, visual | README, architecture; fundação 02 |
| 5–10: aquisição, viabilidade, parser, coletor, APIs, reconciliação | research, replay-poc, normalized-match, architecture; 00A/01/05/14 |
| 11: Excel | Contrato comum, confirmação e conflitos em architecture; template/mapeamento/rollback em 05 |
| 12–14: contas, banco, validação | security-operations, data-model, normalized-match; 02–05 |
| 15: fórmulas | statistics; 06 |
| 16–21: dashboard, jogadores, partidas, mapas, heróis, draft | Contrato/cobertura em normalized-match; 07–09/15 |
| 22–28: composições, sinergia, confrontos, coletivo, ranking, Elo, Wilson | statistics e data-model; 06/10–12 |
| 29–32: comparador, simulador, gerador, ML | statistics; 07/12/13/19 |
| 33–35: hall, conquistas, temporadas | Snapshots versionados em architecture; 16 |
| 36–40: processamento, organização web, API, segurança, auditoria | architecture, security-operations, data-model; 02–06/18 |
| 41–42: exportações, backup | security-operations; 17/18 |
| 43–48: estrutura, sintéticos, testes, performance, hospedagem, CS2 | Estrutura mínima atual; ROADMAP e documentos de operação; 02/18/20 |
| 49–52: roadmap, regras, entrega, solicitação inicial | Este arquivo, AGENTS e phase-00-delivery |

Não criar dezenas de diretórios vazios para módulos futuros. Expandir a estrutura quando existir implementação autorizada e necessária.
