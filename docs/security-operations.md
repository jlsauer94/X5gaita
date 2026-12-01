# Autenticação, autorização e operação

Este documento registra o planejamento original da FASE 00. Em 01/12/2026 os controles de contas/JWT/autorização/RLS foram implementados e testados localmente na FASE 03; o estado efetivo e as limitações estão em [phase-03-delivery.md](phase-03-delivery.md) e [auth-setup.md](auth-setup.md). Controles de replay, coletor, backup, implantação e homologação Supabase real continuam pendentes.

## Auth e permissões

Supabase Auth para cadastro, confirmação de e-mail, login/logout, recuperação e alteração de senha e sessão persistente. Frontend não recebe service_role. FastAPI verifica assinatura, expiração, issuer, audience e algoritmo permitido do JWT, com rotação de chaves e cache limitado. A integração deve seguir os [JWTs documentados pelo Supabase](https://supabase.com/docs/guides/auth/jwts), validando o método de assinatura do projeto quando ele existir.

Separar papel ADMIN/PLAYER de status PENDING/APPROVED/BLOCKED; na UI, esses estados correspondem aos perfis do mestre. Novo usuário nasce PENDING sem acesso competitivo. A cada requisição protegida, consultar status/roles no banco, inclusive com JWT ainda não expirado, para bloqueio efetivo. Perfil autenticado, jogador competitivo, Steam ID e alias são identidades distintas. Aprovação e vínculo de conta são ações administrativas auditadas.

| Operação | Anônimo | Pendente/bloqueado | PLAYER aprovado | ADMIN ativo | Coletor |
| --- | --- | --- | --- | --- | --- |
| Health/version sem dados privados | Sim | Sim | Sim | Sim | Sim |
| Consultar snapshot publicado | Não | Não | Sim | Sim | Não |
| Perfil próprio não competitivo | Não | Somente fluxo mínimo de conta permitido | Sim | Sim | Não |
| Simular/gerar equipes sem gravar oficiais | Não | Não | Sim | Sim | Não |
| Staging, editar/importar/processar/publicar | Não | Não | Não | Sim | Somente enviar e acompanhar próprio job |
| Aprovar, vincular, gerenciar roles e backup | Não | Não | Não | Sim | Não |

Bootstrap de um ADMIN por procedimento local controlado e auditado na FASE 03; nunca pelo cadastro público ou user_metadata editável. Índice único parcial impede um segundo ADMIN inicial. Mudança dessa política exige decisão explícita. Conta administrativa não é determinada por e-mail hardcoded.

## RLS e privilégios

Seguir a [documentação RLS do Supabase](https://supabase.com/docs/guides/database/postgres/row-level-security). Negação por padrão em tabelas e buckets privados. Políticas verificam status aprovado e papel em tabelas protegidas de privilégios. Escrita nessas tabelas não é permitida ao próprio usuário; funções auxiliares, se necessárias, têm search_path fixo e permissões mínimas.

Preferir schema privado para fontes, staging, jobs, auditoria e snapshots não publicados; não expor essas tabelas pelo Data API. Consultas públicas da aplicação passam pelo FastAPI e usam conexão limitada, contexto do usuário definido por transação e políticas de leitura da publicação autorizada. Não usar owner/bypass-RLS como conexão rotineira. Worker possui papel separado, sem acesso externo, e operações administrativas verificam ator antes de enfileirar.

Se alguma operação exigir chave de serviço, isolá-la e testar autorização explícita, pois ela pode contornar RLS. RLS não substitui autorização no backend nem permite confiar em parâmetros de usuário. Testar acesso direto pelo Data API, SQL, Storage e rotas HTTP, não só botões ocultos.

## Segurança de sessão e arquivos

HTTPS em implantação, CORS com origens permitidas, CSP e renderização sem HTML de payload. Não registrar tokens/senhas. Sessão persistente tem estratégia de armazenamento e risco XSS a validar na FASE 03; caso cookies sejam usados, HttpOnly/Secure/SameSite e proteção CSRF apropriada. Logout limpa sessão local; bloqueio no banco impede leitura mesmo com token antigo.

Uploads com nome interno gerado, validação de assinatura e extensão, limites antes e durante leitura, arquivos fora de diretórios executáveis e caminhos confinados. Parser não recebe segredos nem acesso à rede. Processo sem shell, argumentos separados, usuário sem privilégios, temporários exclusivos e limpeza restrita à pasta criada. Capturar stdout/stderr com limite de bytes e sanitização.

Limites iniciais **propostos para teste**, não capacidade garantida: 512 MiB de entrada, 2 GiB de conteúdo descompactado e 180 segundos por tentativa; heap Java máximo proposto 1 GiB. Streaming de bzip2 deve interromper ao ultrapassar limite, inclusive quando tamanho declarado for falso. Timeout encerra árvore do processo. `-Xmx` limita heap, não memória total: aplicar limite do processo/Job Object no Windows e cgroup/container no Linux; medir RSS e memória nativa. Sem isolamento verificável, não aceitar uploads de terceiros em produção.

## Armazenamento e retenção

Preferência preliminar: replays originais no computador do administrador, cópia de trabalho em pasta privada fora do Git; servidor recebe JSON normalizado. Upload remoto fica opcional, em bucket privado com autorização e TTL. SHA-256 não anonimiza o conteúdo. Chat/voz/coordenadas não necessárias devem ser excluídos por minimização.

Política inicial proposta: manter replays autorizados durante POC e até decisão do administrador; não fazer exclusão automática nesta fase. Para operação futura, avaliar 90 dias de replays no servidor e retenção local por capacidade, nunca excluir antes de confirmar backup e política aprovada. Preservar JSONs originais e revisões necessários à reprodução das publicações. Exportações privadas exigem mesmas permissões e publication_id. URLs assinadas, quando necessárias, expiram e não entram em logs.

Coletor futuro usa token aleatório revogável, hash armazenado no backend, escopos mínimos, expiração e identificação do dispositivo. Credencial em Windows Credential Manager, sem service_role e sem chaves administrativas. SQLite local persiste fila com backoff e confirmação idempotente. Não interage com memória, anticheat nem ações do jogo.

## Backup e restauração

Proposta sujeita à capacidade: backup lógico diário do PostgreSQL, antes de migrations e grandes importações; 7 diários e 4 semanais. Objetivos iniciais a validar: RPO de 24h e RTO de 4h, sem garantia até ensaio. Não pressupor backup automático de plano gratuito ou equivalência entre backup do banco e dos objetos Storage.

Inventariar banco, migrations, configurações sem segredos, avatares/objetos privados, replay local autorizado, Excel/JSON originais, versões de parser, manifestos de hashes, publicações e histórico. Backups criptografados com acesso restrito e chave separada; cópia em segundo meio controlado pelo administrador, sem envio externo não autorizado.

Procedimento futuro: registrar snapshot consistente e manifesto → gerar dump e cópia dos objetos → verificar hashes e legibilidade → registrar backup_history → restaurar em ambiente separado → aplicar versões compatíveis → verificar contagens, FKs, RLS, hashes e publication_id → comparar consultas conhecidas. Auth e Storage requerem procedimentos de restauração específicos ao Supabase, a confirmar antes da implantação. Nunca testar restauração sobre produção. Restauração destrutiva exige confirmação explícita e backup prévio. Nenhum backup real foi executado nesta fase.

## Riscos prioritários

| Risco | Mitigação / condição para avançar |
| --- | --- |
| Replay privado indisponível ou incompleto | POC real antes da estratégia definitiva; preservar Excel/manual como contingência |
| Patch quebra campos/parser | Fixar versões, cobertura por build, corpus autorizado e reprocessamento |
| Identidade ou mesclagem errada | IDs fortes, revisão de aliases e conflitos; sem merge ambíguo automático |
| Usuário bloqueado com JWT válido | Status no banco em cada operação e RLS; cache não ignora bloqueio |
| Upload malicioso/expansão de bz2 | Limites de bytes, CPU/memória/tempo e isolamento verificável |
| Publicação mistura dados de versões | Snapshot completo imutável e troca transacional de ponteiro |
| Resultados frágeis por amostra pequena | Wilson, cobertura, amostra e limites interpretativos |
| Custo/volume temporal excede capacidade | Agregar por minuto e medir antes de persistir alta resolução |
| Perda de replays ou backup irrecuperável | Segundo meio, hashes, restore em ambiente separado |
| Dependência instalada incompatível | Ambientes isolados, locks e inventário; JDK 21 ainda ausente |

Controles descritos são requisitos futuros. A documentação e o .gitignore não tornam o sistema seguro por si só.
