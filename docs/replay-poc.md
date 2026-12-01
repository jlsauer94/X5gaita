# Plano da FASE 00A — viabilidade dos replays

**Não iniciada.** Documento preparado na FASE 00; aguardar autorização explícita. Nenhum arquivo candidato foi encontrado no workspace ou nos locais delimitados em `environment.md`. Não solicitar senhas ou chaves no chat.

## Inventário do projeto antes das FASES 00A/01 — 01/12/2026

- Não há parser Clarity/Manta, código Java, JAR, Gradle wrapper, `go.mod`, leitor `.dem` ou integração Python para iniciar processo de parser nos diretórios de produto/testes. Clarity 5.0.1 é somente candidato documental; Manta é alternativa não fixada, sem POC executada.
- O inventário disponível registra Java 8, sem JDK 21/`javac`, Go ausente no PATH e nenhum replay nos locais delimitados. Isso não prova ausência em caminhos personalizados. As dependências de replay não foram instaladas.
- OpenDota, Steam Web API e STRATZ aparecem na pesquisa documental, mas não têm clientes/chamadas no backend, frontend ou scripts. Lobby privado, cobertura, credenciais, quotas e permissões não foram testados.
- Existe importação manual/XLSX de partidas reais, mas ela não lê replay: contrato Pydantic `import-0.1.0`, planilha PARTIDAS/JOGADORES/DRAFT, mapeamento manual de identidade e herói por catálogo/alias/Steam Account ID e prévia autenticada. Aceita resultado/duração/data, dez participações, K/D/A, patrimônio e opcionais como GPM/XPM, last hits, denies, dano/cura; picks/bans podem ser informados na aba DRAFT. Não aceita itens nem eventos gerais.
- `normalized-match.md` é proposta abrangente, não parser nem contrato executável único. O contrato importável é um recorte; `net_worth_series` existe no domínio sintético demo, não na ingestão real. Estatísticas do motor só refletem campos recebidos manualmente/Excel.

Conclusão: **não é possível extrair automaticamente dados de uma partida privada neste estado**. A primeira decisão de aquisição depende da POC 00A com um replay autorizado; a implementação do adaptador fica na FASE 01. Não iniciar FASE 08 contando com estatísticas reais de replay até essa validação.

## Material mínimo e obtenção do replay

O administrador deverá obter um replay real de partida privada do grupo, com uso autorizado, Match ID se o cliente o mostrar e, quando possível, captura do placar final. Informar data, modo de lobby e patch/build observado, sem adivinhar o que não estiver disponível.

Procedimento operacional a verificar no cliente instalado, pois nomes de telas podem variar:

1. No Dota 2, abrir o histórico de partidas do perfil ou a área de assistir/replays e localizar a partida privada recente. Se houver busca por Match ID, usá-la para abrir os detalhes.
2. Se a tela disponibilizar download de replay, iniciar e aguardar conclusão. Se o botão não existir ou indicar indisponibilidade/expiração, registrar a mensagem; não pressupor que todo lobby gera replay recuperável.
3. Na Steam, Biblioteca → Dota 2 → Propriedades → Arquivos instalados → Explorar. A partir da pasta de instalação, procurar `game\dota\replays`. Bibliotecas alternativas podem ser localizadas em Steam → Configurações → Armazenamento. O caminho padrão é apenas candidato.
4. Identificar o `.dem` ou `.dem.bz2` baixado pelo horário e ID quando disponível; verificar que o tamanho parou de mudar e o download terminou. Não renomear extensão nem alterar o original do jogo.
5. Copiar somente o candidato para uma pasta privada indicada pelo administrador, fora do Git, mantendo o original. Não compartilhar publicamente, não adicionar ao repositório e não coletar outros arquivos pessoais.
6. Guardar Match ID e placar em local privado; indicar à execução da FASE 00A o caminho da cópia e o escopo autorizado. O documento de relatório pode conter referências opacas, sem nomes/Steam IDs reais no Git.

Se a partida antiga não estiver disponível, realizar futuramente uma partida privada de teste com condições de lobby documentadas e verificar no cliente se há replay disponível logo após encerrar. Não mudar configurações do grupo nem prometer disponibilidade sem teste. Um replay local existente e autorizado também pode servir de candidato. Não foi confirmada nesta fase uma instrução oficial única de download que cubra todos os lobbies e versões; o procedimento acima é um roteiro condicionado à interface observada, sem comandos de console ou URLs de replay inventados.

## Preparação após autorização

- Confirmar caminho autorizado, privacidade e placar; calcular hashes e tamanho sem alterar original.
- Confirmar JDK 21 e build Gradle em ambiente isolado autorizado. O Java 8 detectado não basta. Não instalar globalmente por iniciativa própria.
- Fixar Clarity 5.0.1 ou versão reavaliada, commit/build e dependências exatas; registrar licença e hashes. Exemplos podem exigir adaptação à API atual.
- Preparar harness local sem servidor público: input privado → validação/descompressão limitada → subprocesso parser → JSON normalizado → relatório. Implementação efetiva do parser de produto pertence à FASE 01.
- Definir limites de input, expansão, memória total/heap, tempo e logs; verificar encerramento de árvore e limpeza em Windows. Limites iniciais propostos constam em `security-operations.md`.

## Matriz de experimentos

| Experimento | Resultado/evidência exigidos |
| --- | --- |
| DEM original | Assinatura, engine, build, leitura até o fim; registrar truncamento/incompatibilidade |
| DEM.bz2 do mesmo conteúdo | Descompressão streaming limitada e hash de DEM igual; transporte pode ter hash diferente |
| Resumo básico | Dez jogadores, dois lados com cinco, herói, vencedor, K/D/A/NW final, ID ou alternativa confiável |
| Conferência manual | Comparar os dez registros com placar; registrar campo por campo e divergências, sem corrigir silenciosamente |
| Draft | Picks, bans, ordem, fase e lado avaliados separadamente; null para indisponível |
| Temporal | Cobertura de NW/XP/nível/eventos; instante/unidade e derivação; não gerar curvas fictícias |
| Repetição | Mesma entrada e versão produzem mesmo resultado canônico, excluindo metadados voláteis |
| Entrada inválida/truncada | Erro explícito, sem publicação, sem caminhos/segredos expostos |
| Recursos | Tempo de parede, pico RSS do processo e filhos, heap configurado, bytes de entrada/saída e versão do ambiente |
| APIs no mesmo Match ID | Disponibilidade, cobertura, latência e divergências; separar HTTP/rede/auth de ausência de dados |

Comparar APIs apenas quando houver ID e autorização de consulta; sem credenciais, registrar não testado, não inventar resposta. OpenDota parte da rota documentada. Steam exige confirmação prévia dos métodos atuais. STRATZ exige confirmação oficial de esquema, acesso e limites. Cachear resposta e limitar tentativas, sem contornar restrições.

## Critério de decisão

Aprovação básica exige os dez jogadores e os dados mínimos corretamente extraídos e conferidos, inclusive NW **final**, com identidade de partida confiável. Sem placar/evidência independente suficiente, registrar extração observada e conferência pendente, sem aprovação plena. Picks/bans e séries temporais têm cobertura separada e não bloqueiam automaticamente o mínimo, desde que limitações sejam explícitas.

Se campos mínimos falharem: avaliar outra estratégia no mesmo parser, comparar Manta caso autorizado ou propor aquisição híbrida/manual. Não inventar complemento. A escolha da fonte principal depende de resultado e aprovação; não consolidar por popularidade da biblioteca. Um replay aprovado comprova somente aquele arquivo/build/modo, não compatibilidade universal. Ampliar corpus autorizado com outros patches e modos antes de garantir suporte mais amplo.

## Modelo do relatório a preencher

| Campo | Situação na FASE 00 |
| --- | --- |
| Replay autorizado / referência privada | Pendente |
| Match ID, modo, patch/build | Pendente |
| Parser/tag/commit/hash | Candidato Clarity 5.0.1; não executado |
| Runtime e dependências resolvidas | Pendente; Java local observado 8 |
| Tamanho original/descompactado/JSON | Não medido |
| SHA-256 de transporte/conteúdo | Não calculado, sem arquivo |
| Campos extraídos / ausentes / derivados | Não observado |
| Comparação com placar e APIs | Não executada |
| Tempo / memória / repetições | Não medidos |
| Erros e advertências | Nenhum teste empírico executado |
| Recomendação e limites de suporte | Aguardam evidência |

## Perguntas necessárias para iniciar a próxima fase

1. O administrador autoriza iniciar a FASE 00A?
2. Qual cópia de replay privado pode ser usada com autorização, e qual Match ID/placar está disponível? Se não houver replay, o plano permanece preparado e a validação pendente.

Escolhas de hospedagem, credenciais e identidade do administrador não bloqueiam a entrega de planejamento e podem esperar suas fases.
