# Instruções do projeto NQS+ Dota Stats

## Escopo e autorizações

- Atualização 01/12/2026: fases 06/07 estão implementadas localmente; fases 08–17 têm avanços parciais. FASE 05A homologada para a arquitetura atual: migrations remotas no head `ed495da5e583`, runtime restrito, RLS/JWT real e painel ADMIN verificados. Conta inicial aprovada por bootstrap auditado. Recuperação Supabase Auth foi recebida e concluída pelo usuário; a senha atualizada foi confirmada na interface. Entrega de e-mail confirmada pelo fluxo real, mas parâmetros SMTP não foram inspecionados. `AUTH_ENABLED=true` somente no `.env` local; `DEMO_MODE=false`. `PGRST002` é pendência não impeditiva; app não usa PostgREST, e o estado do toggle Data API não foi confirmado. Detalhes em `docs/phase-05a-delivery.md`. Replay/API real, Collector, ML avançado e CS2 continuam pendentes.

- Trabalhar por fase e observar autorizações atuais da conversa. Importação manual/Excel de 05, motor/publicação de 06, dashboard de 07 e integração Supabase não destrutiva da FASE 05A foram autorizados. Não inferir que isso autoriza criar/promover a conta ADMIN, enviar e-mails, importar dados privados, publicar o site, replay/API externa, ML avançado ou CS2. Atualizar status sem chamar fases parciais de concluídas.
- A especificação mestre V2.0 orienta o produto. Documentos da FASE 00 são propostas preliminares; `docs/phase-02-delivery.md` registra o escopo implementado e as verificações efetivamente executadas.
- Inspecionar arquivos antes de editar; preservar trabalho existente. Não instalar globalmente, contratar serviços, criar contas externas ou publicar sem autorização. Restaurações destrutivas exigem confirmação.
- Não versionar replays, placares privados, arquivos importados ou segredos. Não solicitar credenciais reais durante planejamento.
- Não implementar CS2 nem machine learning avançado sem autorização específica.

## Implementação futura

- Motor `basic-1.0.0`: `statistics_engine.py`; mudar fórmulas exige nova versão. Runs/publicações não recebem UPDATE/DELETE no runtime. Leitores usam snapshot completo, sem cadastros atuais. Publicar exige digest atual e expected_publication_id; restaurar exige run previamente publicado. Manter lock compartilhado e bloqueio dos lotes publicados. Processamento síncrono limitado a mil partidas; sem benchmark de produção.

- Execução local: `.venv/Scripts/python.exe scripts/serve_local.py` na raiz e `npm run dev` em `frontend`. Sem configuração inicia demo; com Auth configurado exige ambiente separado e não semeia jogadores demo. O lançador anterior serve_demo.py continua disponível somente para demo. Python 3.12 e Node 24 foram usados.
- Bancos testados: SQLite para demo, PostgreSQL embarcado 18.6 e Supabase remoto. No remoto, migrations/RLS/runtime foram verificados; uma sessão real passou por FastAPI, bootstrap ADMIN foi auditado e o painel ADMIN foi acessado após recuperação de senha concluída pelo usuário. O envio real de recuperação foi confirmado; parâmetros SMTP não foram inspecionados. Docker/PostgreSQL 17 não foi executado. Não confundir SQL/RLS com Data API: a aplicação não usa PostgREST.
- Dados `demo_*` não são dados competitivos oficiais. As rotas `/api/v1/demo/*` só existem com APP_ENV development/test e DEMO_MODE=true. Produção com demo ativa falha na configuração. Não adicionar fallback fictício no frontend quando a API falhar.
- Para reproduzir dependências: instalar `backend/requirements.lock` e depois o pacote local com `--no-deps --no-build-isolation`; frontend usa `npm ci`. Evitar atualizar versões implicitamente.
- AUTH_ENABLED=false é o padrão; o `.env` local da FASE 05A está explicitamente em true. Não criar login simulado no produto; testes usam chaves/identidades sintéticas apenas em fixtures. A tela Minha conta informa configuração ausente quando Auth está desativado.
- JWTs aceitos: RS256/ES256, issuer/JWKS derivados do projeto, audience/exp/iat/sub/session_id verificados, identidade e confirmação conferidas com o provedor. Não aceitar HS256, service_role ou metadados editáveis como papel.
- Conexão de migration/bootstrap separada da conexão runtime sem ownership/superuser/bypass RLS. Claims e SET ROLE são locais à transação; nunca receber esses valores do cliente sem validação JWT. Não passar MIGRATION_DATABASE_URL ao processo de produção.
- Um administrador inicial, preparado por CLI para conta já verificada; não promover por cadastro ou endpoint HTTP. Bloqueio é verificado no banco mesmo com JWT ainda válido. Logout revoga a sessão atual e limpa dados locais; não alegar revogação remota em falha de rede.
- Os testes E2E usam portas 5181/8011 e banco separado, sem encerrar servidores do usuário em 5173/8000. O PostgreSQL embarcado é temporário e não instala serviço Windows.
- Cadastros reais usam `/api/v1/admin/catalog` e exigem ADMIN no backend e RLS. Não reutilizar tabelas demo. Edições exigem expected_revision; arquivamento preserva registros e vínculos. Auditoria guarda antes/depois em JSON na mesma transação.
- Importação usa `/api/v1/admin/imports`, contrato Pydantic `import-0.1.0` e três tabelas `app_import_*`. Originais binários e entrada bruta são preservados; runtime PostgreSQL não pode atualizar suas colunas. Preview não é dado ativo. Confirmação revalida e exige revisão/digest; nenhuma sobrescrita/mesclagem automática. Rollback apenas inativa, com motivo e auditoria.
- Confirmação, revalidação, rollback, alterações de catálogo e publicação compartilham o lock transacional `app_import_guard`. Publicar bloqueia rollback dos lotes usados e preserva snapshots históricos. Dados importados só viram consulta oficial após publicação explícita pelo ADMIN.
- Partidas da FASE 04 são metadados privados em app_match_drafts; não publicar, contabilizar ou inventar participantes/estatísticas. O fluxo validado de importação pertence à FASE 05.
- Grants incrementais do catálogo requerem executar novamente grant-runtime em ambiente de contas já preparado. Não flexibilizar RLS nem criar bypass para visualizar o painel.

- Python 3.12, FastAPI, Pydantic, SQLAlchemy 2, Alembic; React/TypeScript/Vite; PostgreSQL/Supabase. Fixar versões e locks ao iniciar a fase correspondente.
- Alembic será a única fonte de migrations, incluindo políticas RLS e funções SQL. Não manter migrations concorrentes no Supabase.
- Java somente no adaptador de replay; Clarity é candidato condicionado à POC. Regras de negócio e estatística ficam em Python.
- Type hints, funções pequenas, logging estruturado sem segredos, exceções explícitas e UTC. Texto e UI em pt-BR, preparados para i18n.
- Dados ausentes são null e têm cobertura explícita; nunca inventar dados, resultados de testes ou capacidades externas. Demonstração deve ser identificada e isolada de produção.
- Mutação oficial é exclusiva do administrador. JWT verificado no backend; status e permissões consultados no banco; RLS como segunda camada. Coletores só enviam para staging.
- Consumidores leem snapshots imutáveis da publicação, incluindo partidas e cadastros históricos. Não ler dados atuais mutáveis para montar uma publicação antiga.
- Fórmulas seguem `docs/statistics.md`; alterações precisam de versão, justificativa e reprocessamento explícito.

## Entrega de fase

Atualizar README, CHANGELOG e ROADMAP, e estas instruções quando necessário. Executar testes e ferramentas pertinentes ao código existente. Distinguir passou, falhou, não executado e não aplicável; documentar limites e benchmarks efetivamente medidos. Entregar escopo, arquivos, banco, funcionalidades, validações, desempenho, segurança, decisões, limitações, comandos e proposta da próxima fase. Parar no limite da fase autorizada.

Ao concluir uma fase autorizada, criar um commit dedicado no repositório local e enviar a branch principal para o GitHub. Preservar no commit apenas fontes, documentação e configurações seguras; nunca incluir `.env`, credenciais, bancos, replays, planilhas privadas ou artefatos locais. Se o remote não estiver configurado, solicitar a URL antes do push.
