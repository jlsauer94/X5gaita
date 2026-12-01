# Entrega da FASE 00 — 30/11/2026

## Resumo executivo

Planejamento inicial do NQS+ Dota Stats concluído como entrega documental. Diretório inicialmente vazio; nenhum projeto sobrescrito. A aplicação completa não foi iniciada. A FASE 00A permanece não iniciada e requer autorização do usuário, conforme seções 50–52 do mestre V2.0.

## Arquivos criados

Na raiz: README.md, CHANGELOG.md, AGENTS.md, ROADMAP.md, .gitignore e .env.example.

Em docs: environment.md, research.md, architecture.md, data-model.md, normalized-match.md, security-operations.md, statistics.md, replay-poc.md e este relatório. Todos são novos; nenhum arquivo existente foi alterado. O texto mestre permanece no anexo original, sem cópia de dados privados para o repositório.

## Banco e funcionalidades

Modelo lógico, constraints e índices propostos em data-model.md. Nenhum banco provisionado, SQL executado ou migration criada. Alembic foi escolhido como futura fonte única de migrations, incluindo RLS.

Operacional nesta entrega: leitura da documentação local. Backend, frontend, autenticação, parser, coletor, importações e análises ainda não existem. Nenhum resultado sintético foi apresentado como real; o único exemplo JSON é explicitamente incompleto e sintético.

## Validações e desempenho

Inspeção do ambiente e consulta documental realizadas. Revisão automatizada executada com `py -3.12 -` (script temporário por stdin): **aprovada**, saída 0; 15 arquivos em UTF-8, 12 links locais existentes, um exemplo JSON sintaticamente válido e 22 entradas de fases (00, 00A, 01–20). Nenhum replay ou arquivo de implementação encontrado. Essa revisão não valida um JSON Schema nem comprova os controles de segurança propostos.

`ruff check .` executado: saída 0, com aviso de que não foram encontrados arquivos Python. Não equivale a validação de backend. Pytest, Mypy, Vitest, Playwright, ESLint, build e cobertura: não aplicáveis nesta fase sem implementação ou manifests de aplicação. Testes reais de parser, banco, RLS, APIs de partida e frontend: não executados. Nenhum teste funcional foi alegado como aprovado. Não há benchmark de tempo, memória ou volume e nenhuma garantia de desempenho.

## Segurança e decisões

Nenhuma dependência instalada, conta criada, segredo solicitado, operação destrutiva realizada ou publicação externa feita. .gitignore previne inclusão acidental de formatos comuns de dados privados; .env.example contém só placeholders. Isolamento de parser, JWT, RLS, autorização e backup são projetos futuros, não controles já operacionais.

Decisões preliminares dentro do planejamento autorizado: monólito modular, worker do mesmo projeto com jobs PostgreSQL, contrato independente da fonte, revisões preservadas, publicação por snapshot completo e Alembic único. Não foram autorizadas nem realizadas escolhas de fornecedor pago ou implantação. Processamento local e Clarity são preferências condicionadas à POC.

## Limitações materiais

- Python 3.12.10 atende a linguagem base. Java 8 não atende o Clarity atual; JDK 21 não localizado. Go e Docker não estão no PATH.
- Steam/Dota/replays não encontrados no alcance delimitado; isso não prova ausência em caminhos personalizados.
- Sem replay privado autorizado, não foi possível extrair campos, conferir placar, medir consumo ou escolher definitivamente a fonte.
- Steam Dota e STRATZ têm detalhes operacionais pendentes de confirmação. Não há garantia de dados privados nas APIs nem de suporte ao patch do grupo.
- Propostas de limites, retenção, RPO/RTO e schema precisam de validação nas fases responsáveis.

## Instruções e próxima fase

Consultar os documentos sem instalar nada:

```powershell
Get-Content -Encoding UTF8 .\README.md
Get-Content -Encoding UTF8 .\docs\architecture.md
Get-Content -Encoding UTF8 .\docs\replay-poc.md
```

Próxima fase proposta: 00A, teste de viabilidade com replay privado real, confronto com placar e APIs disponíveis, medições e recomendação de aquisição. O roteiro para obter a cópia e as duas perguntas necessárias estão em replay-poc.md. **Aguardar autorização antes de executar.**
