# Preparação para Supabase

Atualização FASE 03: o usuário informou não ter projeto e escolheu preparar somente a configuração local. A integração Auth já está implementada; ativação e homologação real seguem pendentes. Seguir [auth-setup.md](../docs/auth-setup.md). PostgreSQL 18.6 embarcado e RLS foram testados localmente, sem criar serviço Windows ou projeto externo. O restante deste documento registra a preparação original da FASE 02.

Nenhum projeto remoto foi criado ou conectado na FASE 02. PostgreSQL via psycopg é o mesmo caminho de persistência preparado para uma futura instância de desenvolvimento Supabase.

Alembic (`backend/migrations`) é a única fonte do schema, incluindo SQL e RLS. Não criar uma segunda cadeia de migrations pelo painel ou Supabase CLI. A migration inicial cria somente cinco tabelas `demo_*`, habilita RLS no PostgreSQL e revoga privilégios de PUBLIC e dos papéis anon/authenticated quando existirem. Não há políticas que liberem essas tabelas ao navegador. O backend local usa o proprietário do banco isolado de demonstração; esse papel não deve virar o papel de consultas competitivas em produção.

Para uma instância futura de desenvolvimento autorizada, configurar `DATABASE_URL` apenas no `.env` local, com o formato `postgresql+psycopg://...` e as opções SSL requeridas pelo provedor. Preferir conexão direta ou pooler em modo de sessão para migrations. Não enviar senhas no chat, não usar banco de produção para demo e não colocar service_role no navegador. A integração Auth, validação JWT e políticas para usuários reais pertencem à FASE 03.

Esta preparação não constitui teste em Supabase. Compatibilidade de conexão, permissões, pooler e políticas será validada quando existir um ambiente autorizado. A FASE 02 pode ser executada com SQLite local ou com PostgreSQL do Docker Compose, sem conta externa.
