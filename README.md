# NQS+ Dota Stats

Every match. Every player. Every stat.  
Play. Analyze. Evolve.

Plataforma privada de análise das partidas semanais 5x5 do grupo NQS+, sem equipes permanentes. Idioma inicial pt-BR; apresentação em America/Cuiaba; timestamps persistidos em UTC. Identificador técnico: `nqs-plus-dota-stats`; pacote: `nqs_plus_dota_stats`; versão: 0.1.0.

## Situação em 01/12/2026

FASE 00 documentada e fases 02–07 implementadas/testadas localmente por autorização incremental. Das fases 08–17 há avanços locais parciais em análises, visualização e exportação; os critérios completos dessas fases não estão todos homologados. Há fundação web, cadastros, importação manual/Excel, snapshots e dashboard. Replay/API externa dependem de 00A/01. **A FASE 05A de integração Supabase foi homologada para a arquitetura atual:** migrations no head `ed495da5e583`, runtime restrito, RLS/JWT real e painel ADMIN verificados; Auth está habilitado apenas no `.env` local, com demo desativada. Bootstrap ADMIN auditado. O usuário confirmou o e-mail de cadastro/callback e concluiu a recuperação real por e-mail; parâmetros SMTP não foram inspecionados.

O modo demo mantém **14 jogadores fictícios, 100 partidas e 1.000 participações**, separado dos dados reais. SQLite e PostgreSQL embarcado 18.6 foram testados. No banco Supabase, 17 tabelas `app_*` e 5 `demo_*` têm RLS; testes com runtime restrito negaram leituras/escritas indevidas e autopromoção. `PGRST002` permanece não impeditivo: o app usa Supabase Auth e FastAPI/SQLAlchemy/PostgreSQL, sem consumo PostgREST. O estado do toggle Data API não foi confirmado; HTTP 503 não é evidência de segurança. A recuperação real foi concluída pelo usuário e o painel ADMIN foi validado. 00A/01, Collector, dados avançados de replay, ML e CS2 continuam pendentes.

## Documentação

Continuidade em outro assistente: [guia de transição para Copilot](docs/COPILOT-HANDOFF.md), com mapa do código, comandos, pendências e texto inicial. Instruções de trabalho em `AGENTS.md` e `.github/copilot-instructions.md`.

FASE 06: motor básico versionado e publicação de snapshots imutáveis. Em Minha conta, ADMIN processa partidas confirmadas e publica/restaura uma execução com justificativa. Membros aprovados consultam snapshots publicados. [Entrega, testes e limites](docs/phase-06-delivery.md).

FASE 07: dashboard/perfis para contas aprovadas usando exclusivamente `/api/v1/publications/current`. Visões de visão geral, jogadores, partidas e heróis têm indicadores, filtros, perfis básicos, tabela paginada de partidas e estados vazio/loading/erro sem fallback sintético. A demo permanece separada. [Entrega, testes e limites](docs/phase-07-delivery.md).

Avanço parcial local das FASES 08–17: detalhes básicos de partidas, draft e cobertura de heróis, combinações, sinergia/rivalidades, Elo, balanceamento de times, recordes e exportação CSV/JSON. A interface publicada agora expõe rankings, combinações, sinergia e simulador. Não representa conclusão de todos os critérios do roadmap; detalhes e pendências em [phase-08-17-delivery.md](docs/phase-08-17-delivery.md).

Atualização FASE 05: em Minha conta, ADMIN pode lançar dez participações ou inspecionar um XLSX, mapear uma aba única, gerar prévia e confirmar um lote. Arquivo original, conflitos, cobertura e auditoria são preservados; rollback retira partidas ativas sem apagar histórico. Dados confirmados só entram em estatísticas após processamento/publicação explícitos na FASE 06. Limite por envio: 2 MiB e cem partidas. A área real requer conta aprovada; a conta inicial ADMIN foi preparada na FASE 05A.

- [Importação: uso, contrato, limites e validações da FASE 05](docs/phase-05-delivery.md).

Atualização FASE 04: cadastros ADMIN de jogadores, heróis, aliases, contas Steam e rascunhos privados de partidas, com arquivamento, controle de revisão e auditoria. Disponíveis em Minha conta após autenticar como administrador; a integração Supabase da FASE 05A foi concluída para a arquitetura atual. Nenhum dado demo virou cadastro real.

- [Entrega e validações da FASE 04](docs/phase-04-delivery.md).

- [Entrega e validações da FASE 00](docs/phase-00-delivery.md).
- [Pendências de replay 00A/01, inventário do parser e roteiro da POC](docs/replay-poc.md).
- [Entrega e validações da FASE 02](docs/phase-02-delivery.md).
- [Entrega e validações da FASE 03](docs/phase-03-delivery.md).
- [Contas: configuração atual e pendências da FASE 05A](docs/auth-setup.md).
- [Entrega, verificações e limites da FASE 05A](docs/phase-05a-delivery.md).
- [Execução local, testes e Docker](docs/development.md).
- [Inventário do ambiente](docs/environment.md).
- [Arquitetura, decisões e fluxos](docs/architecture.md).
- [Modelo relacional preliminar](docs/data-model.md).
- [Contrato normalizado de partida](docs/normalized-match.md).
- [Pesquisa de parsers e APIs, com fontes](docs/research.md).
- [Plano da prova de conceito e obtenção do replay](docs/replay-poc.md).
- [Segurança, armazenamento e backup](docs/security-operations.md).
- [Fórmulas e confiabilidade estatística](docs/statistics.md).
- [Roadmap e critérios de aceite](ROADMAP.md).
- [Instruções para agentes](AGENTS.md) e [histórico](CHANGELOG.md).

## Executar localmente

No `.env` local desta máquina, `AUTH_ENABLED=true` e `DEMO_MODE=false`; `DATABASE_URL` aponta para o papel runtime restrito. `MIGRATION_DATABASE_URL` foi validada e não foi alterada. A API está em `http://127.0.0.1:8000` e o frontend já responde em `http://127.0.0.1:5173`. Não iniciar uma segunda instância em porta ocupada.

As dependências já instaladas podem ser iniciadas no **Prompt de Comando do Windows**, caso a API ainda não esteja rodando:

```bat
cd /d "C:\Users\joao.sauer\Documents\X5gaita"
.venv\Scripts\python.exe scripts\serve_local.py
```

Em um segundo terminal:

```bat
cd /d "C:\Users\joao.sauer\Documents\X5gaita\frontend"
npm.cmd run dev
```

Abrir **http://127.0.0.1:5173** e clicar em **Minha conta**, ou acessar **http://127.0.0.1:5173/#account**. Sem Supabase configurado, essa tela explica a pendência e não simula login. Para usar PowerShell, substituir `cd /d` por `Set-Location`.

Após iniciar, a API fica em http://127.0.0.1:8000 e a documentação de desenvolvimento em http://127.0.0.1:8000/docs. `Ctrl+C` encerra cada processo. Se uma API antiga estiver aberta, reiniciá-la para carregar as novas rotas. O lançador aplica migrations incrementais e, somente em modo demo, seed idempotente; serve no loopback. Se existir `.env`, respeita sua configuração; AUTH_ENABLED e DEMO_MODE não devem estar ativos juntos.

Para instalação limpa, Linux, Compose e comandos de validação, seguir [development.md](docs/development.md). O repositório Git `main` está sincronizado com o remoto; configurações locais e o `.env` permanecem fora do versionamento.
