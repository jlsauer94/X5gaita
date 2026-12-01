# Entrega da FASE 03 — contas, autorização e segurança local

Data: 01/12/2026, America/Cuiaba. Fase autorizada pelo usuário; ao informar que ainda não tem Supabase, ele escolheu preparar a configuração local. Implementação local entregue; integração real com projeto/e-mails/callbacks Supabase permanece pendente. Nenhuma fase posterior foi iniciada.

## Resumo e funcionalidades

Área **Minha conta** integrada à navegação e ao tema NQS+. Sem configuração, a tela explica a pendência e não aceita senhas nem simula criação de conta. Quando configurada, a aplicação usa o cliente oficial Supabase para cadastro, confirmação, login/logout, recuperação e alteração de senha, PKCE, persistência e renovação de sessão.

Perfis PENDING/APPROVED/BLOCKED, papéis ADMIN/PLAYER, nome e avatar de iniciais/cor, aprovação e bloqueio administrativos, solicitação e decisão de vínculo competitivo. Novo usuário confirmado começa PENDING/PLAYER; metadados do cadastro não promovem ou aprovam ninguém. Não há cadastro automático a partir dos jogadores demo. O único ADMIN inicial depende de bootstrap local para conta previamente verificada; índice único impede outro administrador.

Rotas protegidas verificam token, confirmação no provedor, revogação de sessão, status e papel no banco a cada requisição. Conta bloqueada pode consultar seu status mínimo e sair, mas não consultar dados protegidos, editar perfil ou pedir vínculo. Aprovação libera acesso como PLAYER, sem promover ADMIN. Dados competitivos oficiais ainda não existem: o endpoint protegido de disponibilidade informa ausência de publicação, sem reutilizar a demo.

## Arquivos

Novos módulos backend: `auth_models.py`, `auth_schemas.py`, `jwt_auth.py`, `account_service.py`, `auth_routes.py` e `account_admin.py`. Atualizados configuração, API e registro de modelos no Alembic. Nova migration `e201ecb98ae3_accounts_roles_and_session_revocation.py` preserva a migration anterior e os dados existentes.

Novos testes: `test_auth.py`, `test_jwks.py`, `test_rls.py`; fixtures e testes de regressão ajustados às novas tabelas/rotas. Novos lançadores `scripts/serve_local.py` e `scripts/test_postgres.py`; serve_demo continua disponível e aceita porta de teste.

Frontend: `src/auth/` contém cliente/contexto, API autenticada, telas, estilos e testes controlados. Navegação, tipos, inicialização, configuração Vite/Playwright e Nginx atualizados. Locks/manifests, CI, .env.example, README, CHANGELOG, AGENTS, ROADMAP e documentação de segurança/Supabase atualizados. Não foram adicionados replays, usuários privados ou credenciais.

## Banco e migrations

Sete tabelas novas: `app_profiles`, `app_user_roles`, `app_players`, `app_account_links`, `app_link_requests`, `app_revoked_sessions` e `app_audit_logs`. IDs internos UUID validados, timestamps timezone-aware em UTC, FKs, checks de status/papel e unicidade de ADMIN, usuário/jogador vinculado e solicitação por usuário/jogador. Dados de contas não compartilham as tabelas `demo_*`.

No PostgreSQL, todas as tabelas de conta têm RLS. A migration revoga acesso de PUBLIC/anon/authenticated e instala quatro funções auxiliares com search_path fixo e políticas de self-service/admin. Grants ao papel runtime são uma etapa explícita de provisionamento, sem conceder propriedade, superuser ou bypass. As claims verificadas e o SET ROLE são locais à transação e não permanecem no pool.

Conexão administrativa de migrations/bootstrap e conexão rotineira são separadas. Fora dos testes, rotas de conta recusam conexão proprietária/superuser/bypass RLS. Bootstrap e preparação de grants não são endpoints HTTP. A aplicação não armazena senha de usuário ou service_role. Auditoria registra ator, ação, entidade, horário e mudanças de status; histórico detalhado de cada valor de perfil e interface geral de auditoria ficam para os módulos administrativos posteriores.

## Segurança implementada

- JWT RS256/ES256 com assinatura, issuer/audience/exp/iat/sub/session_id; rejeição de HS256, role de serviço, IDs inválidos e assinatura adulterada. Issuer e JWKS derivados da origem HTTPS configurada, sem seguir jku/x5u do token.
- JWKS com cache de cinco minutos, refresh limitado para chave desconhecida e falha fechada em erro. Confirmação da identidade e e-mail via endpoint do provedor antes de acessar o banco de contas.
- Pydantic proíbe campos extras na edição do próprio perfil/vínculo. Privilégios são lidos de tabelas protegidas, não da interface, JWT metadata ou parâmetro enviado pelo usuário.
- Bloqueio com efeito em novas requisições mesmo mantendo o JWT; logout revoga o session_id atual. Cache e chaves de armazenamento da aplicação são removidos inclusive em falha de saída no provedor; a UI informa revogação não confirmada em falha de rede.
- Rate limit em memória por processo: 120 tentativas protegidas/IP/minuto. CORS admite apenas origens configuradas e métodos/headers necessários. Respostas sem cache e erros sem SQL, URLs de conexão ou segredos; validação de settings oculta entradas nos erros.
- Nginx preparado com CSP e access log sem query string. Ainda não executado em Docker. Não há cookies de autenticação ambiente; a API recebe Bearer e o SDK gerencia persistência local, com a limitação de exposição a XSS em dispositivo comprometido.
- Upload de avatar não implementado: iniciais/cor evitam criar bucket ou pipeline de arquivo nesta fase. Não houve provisionamento ou teste real de Storage.

## Validações

O PostgreSQL 18.6 embarcado foi instalado apenas como dependência de teste no .venv e iniciado sob `.tmp`, sem serviço Windows, conta externa ou instalação global. Os testes criam schemas/roles locais isolados, encerram o servidor e preservam arquivos temporários ignorados para reutilização. Não acessam Supabase real.

Resultados finais são registrados após a execução nesta entrega: suíte Python em SQLite + PostgreSQL, RLS com SQL efetivo e conexão runtime sem privilégios; testes JWT com RSA/EC, cache/rotação, configuração e rate limit; testes frontend com SDK controlado e navegador desktop/celular emulado. Não confundir os testes de UI com autenticação real no provedor.

Checks previstos/executados nesta fase: Ruff, formatação Python, Mypy strict, Alembic upgrade/check, pip check, ESLint, Prettier, Vitest, TypeScript/Vite e Playwright. Os números efetivos estão no registro final abaixo. As três marcações de skip correspondem exclusivamente a testes RLS no parâmetro SQLite; as respectivas variantes PostgreSQL foram executadas.

## Decisões e limitações

Supabase permanece como provedor, sem substituição por autenticação caseira. O usuário escolheu não criar projeto agora; a tela de configuração ausente é intencional. Testes usam assinaturas e identidades sintéticas somente nas fixtures. Não há conta administrativa fictícia, senha padrão ou bypass JWT de desenvolvimento no produto.

Somente chaves públicas `sb_publishable_` e assinatura assimétrica são suportadas nesta implementação; projetos legados exigem migração/adaptação antes de ativar. O runtime precisa de PostgreSQL e papel limitado; SQLite continua somente demo/testes. RLS local em PostgreSQL 18.6 não homologa PostgreSQL 17 do Compose, Supabase Data API, pooler, SMTP ou callbacks reais. Docker/Nginx/CI remotos não foram executados nesta máquina.

O núcleo privado e o contrato de publicação não têm dados oficiais. Cadastros competitivos completos, importações, motor, Elo, replays e coletor permanecem em suas fases; ML e CS2 não foram implementados. Alteração de senha é feita no provedor; políticas de senha, confirmação e URLs permitidas precisam ser configuradas e homologadas no projeto real.

## Desempenho e execução

Build foi separado em chunk principal de aproximadamente 428 kB (131 kB gzip), cliente Auth carregado sob demanda de 219 kB (57 kB gzip) e CSS de 39 kB (10 kB gzip). Isso é medição do build local, sem garantia de latência/capacidade da plataforma. Não foram feitos benchmarks de usuários simultâneos, provedor externo, importação ou datasets maiores.

Comandos exatos para abrir a versão local, configurar futuramente o provedor, preparar papéis e executar os testes estão em [auth-setup.md](auth-setup.md). A API precisa ser reiniciada para carregar as novas rotas. Testes E2E usam 5181/8011 e banco próprio, preservando o Vite do usuário em 5173.

Próximo passo operacional: disponibilizar um projeto Supabase de desenvolvimento quando autorizado e homologar e-mail, sessão/callbacks, conexão e permissões hospedadas. FASE 04 exige nova autorização; 00A/01 continuam pendentes. Nenhuma publicação externa realizada.

## Registro final de validação

| Verificação | Resultado executado |
| --- | --- |
| Pytest, SQLite + PostgreSQL 18.6 real | **61 aprovados, 3 skips** exclusivamente nas variantes SQLite dos testes RLS |
| Cobertura Python | **90% arredondado** (754 de 841 instruções); inclui CLI e caminhos de erro não cobertos |
| RLS com SQL real | Isolamento entre perfis, autopromoção negada, demo inacessível ao runtime, metadados falsos ignorados, conexão sem superuser e bloqueio de anon/authenticated aprovados |
| JWT | Assinatura RSA/EC, issuer/audience/exp/iat, IDs, HS256/serviço negados, e-mail confirmado e JWKS/rotação testados |
| Autorização HTTP | Anônimo, pendente, jogador, admin, bloqueio com mesmo JWT, vínculo com aprovação e conflito, sessão revogada e ADMIN único testados |
| Ruff / format check | Aprovados, 27 arquivos Python no escopo |
| Mypy strict | Aprovado em 15 arquivos fonte |
| Alembic | Upgrade local aplicado, head e201ecb98ae3; check sem novas operações |
| pip check | Nenhuma dependência incompatível detectada |
| Vitest | **12 aprovados**, com respostas controladas do SDK/API; inclui logout com falha do provedor |
| Playwright / Edge | **8 aprovados**, desktop e celular emulado; fundação, conta sem configuração e separação demo/contas |
| ESLint / Prettier / TypeScript / build | Aprovados |
| Revisão visual | Tela Minha conta em desktop e captura móvel geradas; desktop inspecionado visualmente e ausência de overflow móvel testada |
| Supabase real / e-mails / callbacks / Storage / Docker / CI remoto | **Não executados** |

A rodada Python final levou aproximadamente 22 s; a rodada E2E observada levou 12,7 s. São tempos de suíte, não benchmarks de produção. Falhas intermediárias foram corrigidas: associação acessível do campo de senha, inicialização assíncrona do SDK compatível com lint e isolamento do servidor de teste em outro processo/porta sem encerrar o Vite do usuário. Não há testes finais reprovados no escopo executado.
