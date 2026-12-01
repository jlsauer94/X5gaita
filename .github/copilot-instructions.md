# NQS+ Dota Stats — continuidade

Leia `AGENTS.md` e `docs/COPILOT-HANDOFF.md` antes de editar. O guia registra implementação, limites, comandos e autorização; não presuma que todo o roadmap está implementado.

- Trabalhe por fase. Até 06 foi autorizado e entregue localmente. A migração de assistente NÃO autoriza iniciar 07; aguarde pedido explícito.
- Preserve código existente. Não recrie o projeto, atualize dependências implicitamente, apague bancos ou altere serviços externos.
- Mantenha demo isolada de dados reais. Supabase real não foi configurado. Não crie login fictício nem relaxe JWT, permissões ou RLS para demonstrar telas.
- Membros aprovados leem snapshots publicados imutáveis, incluindo nomes/cadastros históricos. Não monte publicação antiga com tabelas atuais. Só ADMIN altera dados/processa/publica.
- Alembic é a única autoridade de migrations. Originais importados, runs e publicações são preservados. Respeite o lock `app_import_guard` e revisões/digests/ponteiro esperado.
- Fórmulas seguem `docs/statistics.md`, versão `basic-1.0.0`. Mudanças precisam de versão e reprocessamento explícito. Ausências são null e têm cobertura.
- UI/texto em pt-BR, timestamps UTC. Python 3.12; dependências e locks existentes. Execute checks pertinentes; nunca declare teste não executado como aprovado.
- Não implemente replay/API externa sem viabilidade; Elo, ML e CS2 permanecem fora da etapa atual. Não publique, crie contas ou peça segredos sem autorização.
- Seja breve nas respostas e econômico nas leituras. Evite varrer `.venv`, `node_modules`, `.tmp` e artefatos. Não delegue a múltiplos agentes sem pedido explícito do usuário.
