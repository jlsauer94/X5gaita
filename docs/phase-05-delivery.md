# FASE 05 — importação manual e Excel

Em 01/12/2026, o pedido “próxima etapa” após 04 autorizou o recorte sem Dota da FASE 05: manual/Excel, validação, prévia, confirmação e rollback. Nenhuma partida privada do grupo foi importada nesta entrega. A fase híbrida completa ainda depende dos adaptadores replay/API das fases 00A/01. FASE 06 não foi iniciada.

## Funcionalidades e uso

Em **Minha conta → Importar partidas**, um ADMIN aprovado pode:

1. Lançar data/hora, fuso da origem, duração em segundos, vencedor e dez participações com jogador, herói, K/D/A e patrimônio final. Os seletores usam cadastros reais ativos; estatísticas não recebem valores por padrão.
2. Baixar o modelo XLSX com PARTIDAS/JOGADORES/DRAFT, selecionar/arrastar um arquivo e inspecionar cabeçalhos/amostra. Para aba única, mapear colunas originais aos campos canônicos.
3. Gerar e revisar a prévia: erros por partida, possíveis duplicatas, participantes, horário UTC e cobertura de draft/bans/estatísticas avançadas.
4. Confirmar lotes sem erros. Possíveis duplicatas exigem reconhecimento de todas as candidatas e justificativa de dez caracteres. Se cadastros ou dados ativos mudarem, revalidar e revisar novamente.
5. Consultar histórico paginado, reabrir lotes, baixar original e reverter um lote confirmado com motivo. Rollback inativa partidas sem apagar original, conteúdo normalizado, prévia ou auditoria.

**Sem Supabase configurado, a área real permanece inacessível.** Não há administrador fictício no produto. Para autenticação real, seguir [auth-setup.md](auth-setup.md). Testes de interface interceptam a API; autorização foi testada separadamente com JWT assinado e bancos locais.

## Contrato e planilha

`import_schema.py` é a definição Pydantic executável `import-0.1.0`, um recorte do [contrato amplo planejado](normalized-match.md). Manual/Excel usam o mesmo serviço. Inclui jogo dota2, modo standard-5x5, namespace nqs/dota2, ID externo opcional, início UTC, duração, vencedor, participantes, draft opcional e cobertura de bans. A API manual aceita até cem partidas; a tela básica lança uma por vez. Não há adaptador externo nesta fase.

Validação mínima: dez jogadores distintos, cinco por lado, dez heróis distintos, referências ativas, K/D/A/patrimônio inteiros não negativos, vencedor radiant/dire e duração positiva até 86.400 segundos. Posições informadas não se repetem na equipe. Draft valida picks contra participações/lados, bans repetidos/sobrepostos e ordens repetidas. Resultado desconhecido, empate ou abandono não pode ser confirmado neste recorte. Entradas manuais incompletas podem gerar prévia com erros, sem entrar nos dados ativos.

Regras Excel:

- PARTIDAS: ID_PARTIDA, DATA, HORARIO, DURACAO_MINUTOS ou DURACAO_SEGUNDOS, TIME_VENCEDOR; patch, temporada e observações opcionais. JOGO/MODO, se informados, devem ser Dota 2/standard-5x5; ausentes usam o escopo explícito da tela. ID_PARTIDA usa namespace nqs, sem presumir ID da Valve.
- JOGADORES: ID_PARTIDA, jogador por UUID/nome/alias ou Steam Account ID cadastrado, lado radiant/dire, herói por UUID/nome/alias e K/D/A/NETWORTH. RESULTADO, se informado, deve concordar com o vencedor. Não inferir vencedor de estatísticas finais.
- DRAFT pode ter somente cabeçalhos; eventos trazem ID, TIPO PICK/BAN, herói e lado/ordem/fase opcionais. Aba única contém metadados repetidos e participações, sem draft. A API manual também aceita eventos de draft.
- Aliases usam NFKC/casefold/espaços normalizados. Ambiguidade, referência arquivada, Steam desconhecido ou divergente bloqueiam a partida. Não criar nem fundir cadastros automaticamente.
- Datas: células Excel, AAAA-MM-DD ou DD/MM/AAAA com HH:MM[:SS], ou INICIO_UTC ISO. Data sem horário gera erro. Horário sem offset usa fuso IANA escolhido, padrão explícito America/Cuiaba, com regras históricas. Horários locais inexistentes/ambíguos exigem offset explícito.
- Ausências obrigatórias geram erro; opcionais ficam null, com cobertura por campo. Não interpretar separadores de milhares. Bans desconhecidos não viram zero: bans_complete=false. BANS_COMPLETOS aceita booleano Excel, não texto; cobertura completa exige draft informado.

Erros estruturais de XLSX retornam 422 antes de criar lote: arquivo ilegível, cabeçalhos conflitantes, órfãos entre abas ou resultado individual inconsistente. Para corrigir conteúdo, criar novo lote; revalidar reaplica a mesma entrada aos cadastros/dados atuais.

## Banco e reconciliação

Migration Alembic **7c4deb0c9a3c**, sucessora de d0d32a34443d:

| Tabela | Finalidade |
| --- | --- |
| app_import_batches | Original binário, SHA-256, entrada bruta/fuso, relatório, autor, revisão, estado e motivo de rollback |
| app_imported_matches | JSON normalizado privado, origem/lote, namespace/ID, digest, ativo e bloqueio de rollback |
| app_import_guard | Lock transacional compartilhado entre confirmações, revalidações, rollback e alterações de catálogo |

Estados: PREVIEW → CONFIRMED → ROLLED_BACK. Não há DELETE ou edição de conteúdo confirmado. Rascunhos de 04 continuam em app_match_drafts; não são convertidos automaticamente. Demonstração permanece em demo_*.

Digest ordena participantes e desconsidera IDs externos/anotações para bloquear partidas idênticas. Mesmo namespace/ID com conteúdo diferente gera conflito, sem sobrescrita. Jogadores iguais com início a até dez minutos geram possível duplicata, inclusive dentro do lote. A heurística não comprova identidade e exige decisão registrada; fontes sem ID comum não são fundidas. Índices únicos parciais protegem IDs/digests ativos; após rollback é possível corrigir e reimportar.

Auditoria e mudança de estado são transacionais. Revisão/digest impedem confirmar prévia antiga. Lock e unicidade impedem confirmação simultânea da mesma partida. Lotes com partidas locked=true rejeitam rollback. O bloqueio foi testado; vinculação automática a publicação pertence à FASE 06, que deverá compartilhar o lock ao publicar e materializar snapshots imutáveis com cadastros históricos. Registros importados ainda não são publicação nem ranking oficial.

## Segurança e limites

Todas as rotas `/api/v1/admin/imports` exigem JWT verificado e ADMIN aprovado no banco, com RLS no PostgreSQL. Runtime recebe SELECT/INSERT e UPDATE apenas em colunas do ciclo de vida: original, entrada bruta e payload confirmado não podem ser sobrescritos por esse papel, mesmo com claims ADMIN. Downloads administrativos usam nomes fixos, no-store e nosniff. Histórico não carrega blobs para listar lotes.

Limites: 2 MiB por corpo, cem partidas, três abas ou aba única, 3.000 linhas por aba, quarenta colunas, cem mil células e 2.000 caracteres por célula. ZIP: 128 entradas e 20 MiB descomprimidos. Sem extração; leitura read-only com fechamento; XML com defusedxml. Fórmulas, macros, criptografia e vínculos externos/hyperlinks rejeitados. Parsing XLSX sai do event loop. Originais ficam no banco privado, fora do repositório. Não há XLS/CSV ou armazenamento externo neste recorte.

Novas dependências fixadas: openpyxl 3.1.5, defusedxml 0.7.1 e transitiva et_xmlfile 2.0.0. Nada instalado globalmente. Referências: [proteção XML do openpyxl](https://openpyxl.readthedocs.io/en/stable/) e [read-only/fechamento](https://openpyxl.readthedocs.io/en/stable/optimized.html).

## Validações e desempenho

- **88 testes Python passaram**, SQLite/PostgreSQL embarcado 18.6; **quatro skips** são variantes PostgreSQL no SQLite. Cobertura global **91%**, 1.471/1.617 instruções; import_routes 98%, import_service 94%. Rodada final: 63,25 s.
- Casos: manual/XLSX autenticados, template/mapeamento, aliases/Steam, UTC/DST, estatísticas/equipes/draft inválidos, duplicatas/conflitos, reconhecimento, catálogo alterado, revisão antiga, concorrência, original preservado, grants por coluna, rollback/auditoria/bloqueio, HTTP/RLS e ZIP/fórmulas/macros/cabeçalhos.
- **15 testes Vitest passaram** e **12 testes Playwright passaram** em desktop/celular emulado (24,6 s), incluindo manual → prévia → confirmação → rollback e mapeamento Excel. Fixtures de UI não homologam o provedor externo. Inspeção visual levou a ajuste de apresentação dos campos, verificado novamente nos testes de importação.
- Ruff/formatação, Mypy strict (22 fontes), ESLint, Prettier, TypeScript/build e pip check passaram. Upgrade incremental aplicado no banco demo; Alembic check sem diferenças. Não houve teste remoto de CI, Docker/Compose ou Supabase.

Após o ajuste visual, os dois casos de importação desktop/celular passaram novamente (16,3 s), com build e Prettier check aprovados. Build observado: JavaScript principal 448,85 kB (136,18 kB gzip), Auth sob demanda 218,90 kB (56,75 kB gzip), CSS 41,91 kB (10,29 kB gzip).

Benchmark reproduzível: `scripts/benchmark_import.py` cria SQLite temporário via migrations e catálogos sintéticos, lê cem partidas/1.000 participações e gera prévia sem guardar lotes. Windows 11/Python 3.12.10, XLSX 35.108 bytes: parsing **0,488 s**, validação **0,310 s**, total **0,798 s**, cem registros válidos/zero erros. Pico de alocações Python via tracemalloc **2,8 MiB**, não RSS. Medição local única, sem rede/JWT, confirmação, PostgreSQL ou histórico preexistente; não é garantia de produção. Cargas maiores e histórico crescente não medidos. Busca de candidatas percorre histórico ativo e precisa revisão antes de grandes volumes.

## Arquivos e execução

Principais: import_models.py, import_schema.py, excel_import.py, import_service.py, import_routes.py, migration acima, test_imports.py, ImportAdmin.tsx, tests/imports.spec.ts e scripts/benchmark_import.py. Integrações em auth routes, grants, lock de catálogo, downloads, Minha conta e CSS. README, CHANGELOG, ROADMAP, AGENTS e contrato atualizados.

Na raiz do projeto, PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e ./backend
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
.\.venv\Scripts\python.exe -m ruff check backend/src backend/tests backend/migrations scripts
.\.venv\Scripts\python.exe -m mypy --config-file backend/pyproject.toml
.\.venv\Scripts\python.exe scripts/test_postgres.py --cov=nqs_plus_dota_stats --cov-report=term-missing
.\.venv\Scripts\python.exe scripts/benchmark_import.py
```

Em frontend: `npm.cmd run lint`, `npm.cmd test`, `npm.cmd run build`, `npm.cmd run format:check` e `npm.cmd run test:e2e`. Servidores E2E próprios em 5181/8011, preservando instâncias do usuário. Execução normal: `.venv\Scripts\python.exe scripts\serve_local.py` na raiz e `npm.cmd run dev` em frontend; abrir http://127.0.0.1:5173/#account.

Em banco de contas já configurado, aplicar migration com conexão administrativa e repetir `python -m nqs_plus_dota_stats.account_admin grant-runtime --role nqs_request --login NOME_DO_LOGIN_DE_APLICACAO`, usando Python da .venv e login real existente. Não repetir bootstrap, usar proprietário na API ou passar segredos na linha de comando. Nenhum ambiente externo foi provisionado.

## Limitações e próxima fase

Supabase remoto, e-mails/callbacks reais, Data API hospedado, Docker/Compose, Linux/CI remoto e aparelhos físicos não executados. Replay/API aguardam 00A/01; sem parser, coleta, itens, séries temporais ou reconciliação automática de provedores. A importação não publica nem processa estatísticas. A demo continua sendo a única fonte visual de estatísticas até o motor/publicação.

Próxima proposta: **FASE 06**, fórmulas versionadas, cobertura, execuções reproduzíveis e snapshots completos/imutáveis, preservando publicação anterior em falhas. Aguardar nova autorização.
