# Fórmulas e regras de interpretação

FASE 06 implementa as métricas básicas da tabela e Wilson em `statistics_engine.py`, versão `basic-1.0.0`. Combinações, Elo e previsão abaixo continuam especificações de fases futuras. Versionar implementação, parâmetros, universo de partidas e publicação. Valores ausentes não são zero. Contagem de observações válidas e cobertura acompanham cada métrica. Arredondar somente a apresentação. [Entrega e limites](phase-06-delivery.md).

| Métrica | Fórmula / denominador |
| --- | --- |
| Win Rate | vitórias / partidas elegíveis ×100; zero elegíveis → null |
| KDA da partida | (K+A)/max(D,1), somente com K/D/A conhecidos |
| KDA agregado | (ΣK+ΣA)/max(ΣD,1), mesmo conjunto completo de participações |
| KDA médio | média dos KDAs de partidas válidas; diferente do agregado |
| Kill Participation | (K+A)/kills da equipe ×100; denominador zero ou incompleto → null |
| Kill Share | K/kills da equipe ×100; denominador zero ou incompleto → null |
| Net Worth Share | NW individual/NW da equipe ×100; exigir totais completos e positivos |
| NW por minuto | NW final/(duração em segundos/60); não equivale a GPM |
| Pick Rate | partidas com pick do herói/partidas com picks completos elegíveis ×100 |
| Ban Rate | partidas com ban do herói/partidas com bans completos elegíveis ×100 |
| Contest Rate | partidas com pick ou ban/partidas com draft completo elegíveis ×100 |
| WR do herói | vitórias/participações elegíveis do herói ×100 |

Numerador e denominador usam exatamente o mesmo filtro e universo de cobertura. Não duplicar pick presente no draft e nas participações. Empates/abandonos não têm regra oficial aprovada: preservar e excluir dos universos competitivos até decisão explícita, exibindo a exclusão. O KDA com D=0 segue o mestre, não infinito.

## Combinações e sinergia

Em cada equipe: C(5,2)=10 duplas, C(5,3)=10 trios, C(5,4)=5 quartetos e C(5,5)=1 quinteto. São 26 por equipe, 52 ocorrências por partida, com IDs ordenados e chaves canônicas; nunca misturar adversários como aliados. Estatísticas dos integrantes não devem ser rotuladas como totais da equipe.

Ganho observado para A+B: WR juntos − (WR de A sem B como aliado + WR de B sem A como aliado)/2. Usar filtros equivalentes e exibir as três amostras. Para grupos maiores, cada integrante é comparado com e sem a combinação completa, documentando a definição. Se alguma amostra não existir, ganho é null. Separar adversário e ausência quando possível. Associação não prova causalidade; a matriz de aliados é simétrica, enquanto confrontos são direcionais. Sem empates, WR(A contra B)+WR(B contra A)=100% sobre o mesmo conjunto.

## Wilson

Para p=vitórias/n e z=1,959963984540054 (95%), limites:

```text
(p + z²/(2n) ± z*sqrt(p*(1-p)/n + z²/(4n²))) / (1 + z²/n)
```

n=0 → sem intervalo. Rankings por limite inferior também mostram WR bruto, n e limite superior. Faixas configuráveis: 0 sem histórico; 1–4 insuficiente; 5–9 pequena; 10–29 moderada; >=30 ampliada. Não são garantia de significância. As 52 ocorrências da mesma partida não são amostras independentes; avaliar bootstrap por partida/sessão quando apropriado e houver base.

## Elo e simulação

Rating inicial 1500, K=32, escala 400, configuráveis e versionados. Rating da equipe = média dos ratings anteriores dos cinco participantes.

```text
E = 1 / (1 + 10 ** ((R_adversario - R_equipe) / 400))
R_novo = R_anterior + K * (S - E)
S = 1 na vitória; 0 na derrota
```

Atualizar todos simultaneamente a partir do estado anterior, sem KDA/NW como modificador. Persistir antes/depois, delta, E, algoritmo e parâmetros. Ordem por UTC e desempate persistido chronology_order; revisão antiga invalida histórico dependente. Reprocessamento deve ser idempotente para mesmos inputs/configuração.

Simulador usa Elo e informa incerteza/ausência de histórico; não soma WR de combinações para produzir probabilidades. Balanceamento de dez jogadores avalia 126 divisões se lados equivalentes, ou 252 orientações se vantagem de lado for modelada. Restrições inviáveis retornam explicação, sem relaxá-las silenciosamente. Simulações não alteram dados oficiais.

## Estatística descritiva e previsão futura

Definir convenções de desvio/variância amostral (n−1, n<2 → null), percentis e interpolação antes da implementação; não alterá-las entre telas. CV só com média válida e não nula e interpretação adequada. Filtros por posição, patch, período e temporada evitam comparações incompatíveis. Net worth/KDA isolados não medem habilidade universal.

Machine learning somente com autorização e base suficiente: dados pré-partida, divisão cronológica, prevenção de leakage, regularização e comparação fora da amostra com Elo e baseline 50%. Avaliar Brier, log loss, accuracy, ROC-AUC quando definida e calibração. Não utilizar resultado, KDA ou NW finais da própria partida como preditores.
