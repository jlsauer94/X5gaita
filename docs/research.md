# Pesquisa preliminar de fontes e parsers

Consulta documental em **30/11/2026**. Evidência documental não equivale a execução local. As referências em branches `master` são mutáveis; a FASE 00A deverá registrar commit exato, hashes e dependências resolvidas antes de compilar. Nenhum replay ou Match ID foi consultado. Não há conclusão empírica sobre partidas privadas ou patch atual.

## Comparação

| Candidato | Evidência documental | Requisito / licença | Limite e decisão preliminar |
| --- | --- | --- | --- |
| Clarity | README e build indicam 5.0.1; Java 21; resumo final, entidades e eventos | JDK 21 e Gradle para build; licença de três cláusulas BSD | Primeiro candidato, condicionado à POC; não é extrator pronto do contrato NQS+ |
| Manta | Parser de baixo nível voltado a Source 2; callbacks exigem interpretação | go.mod: `go 1.23`, `toolchain go1.24.5`; MIT | Alternativa se cobertura/manutenção ou implantação do Clarity forem inadequadas; versão final ainda não fixada |
| OpenDota Core | Plataforma aberta com parsing de replays | MIT no core | Referência de arquitetura e normalização, sem implantar sua infraestrutura completa |
| OpenDota API | Especificação do core contém rota de detalhes por Match ID | Política do serviço separada da licença do código | Fonte complementar; disponibilidade de lobby privado não demonstrada |
| Steam Web API | Visão geral oficial de APIs e autenticação | Termos Steam; acesso depende da interface | Endpoints históricos de Dota não confirmados nesta consulta |
| STRATZ | Página oficial oferece GraphQL e explorador | Serviço sujeito a termos e permissões próprias | Esquema, autenticação operacional, quotas e dados privados pendentes de confirmação |

## Clarity e Source 2

O [README do Clarity](https://github.com/skadistats/clarity/blob/master/README.md) indica 5.0.1 e Java 21+. O [build](https://github.com/skadistats/clarity/blob/master/build.gradle.kts) confirma toolchain 21 e dependência `clarity-protobuf` em intervalo `[7.0,8.0-SNAPSHOT)`. Para reprodução, resolver e fixar versão exata, sem depender de intervalo móvel. O [changelog](https://github.com/skadistats/clarity/blob/master/CHANGELOG.md) registra 5.0.1 em 05/10/2026 e mudanças incompatíveis na linha 5.0. Não usar apenas a antiga página GitHub Releases para escolher a versão.

A [licença](https://github.com/skadistats/clarity/blob/master/LICENSE) tem três condições BSD: preservar avisos em redistribuição e não sugerir endosso dos autores. Auditar também bibliotecas transitivas antes de distribuir binários.

O [exemplo oficial](https://github.com/skadistats/clarity-examples/blob/master/README.md) mostra identificação do engine, build e versão do jogo. A cobertura NQS+ precisa ser verificada por campo e arquivo; resumo final não garante séries temporais completas nem bans. O parser fornece estruturas; parte da semântica terá de ser derivada e documentada.

## Manta

O [README](https://github.com/dotabuff/manta/blob/master/README.md) explicita Source 2 e callbacks de baixo nível. O [go.mod](https://github.com/dotabuff/manta/blob/master/go.mod) consultado declara Go 1.23 e toolchain 1.24.5. A [licença MIT](https://github.com/dotabuff/manta/blob/master/LICENSE) exige preservação do aviso. Não foi fixado tag nem comprovada paridade de campos com Clarity. Compilar e testar só após autorização da POC.

## OpenDota

Fontes: [documentação da API](https://docs.opendota.com/), [especificação mantida no core](https://github.com/odota/core/blob/master/svc/api/spec.ts), [core](https://github.com/odota/core), [licença](https://github.com/odota/core/blob/master/LICENSE). A documentação renderizada não forneceu texto legível nesta ferramenta; o código da especificação foi consultado como evidência adicional. O candidato é `GET https://api.opendota.com/api/matches/{match_id}`. Não houve chamada de partida. Quotas, autenticação opcional/obrigatória e campos disponíveis precisam ser registrados no teste, sem pressupor gratuidade ilimitada. Licença MIT do core não concede acesso irrestrito ao serviço ou às imagens.

## Steam

A [visão geral oficial Steamworks](https://partner.steamgames.com/doc/webapi_overview) é a referência inicial. A tentativa de consultar a página `IDOTA2Match_570` não teve conteúdo acessível pela ferramenta; não constitui prova de remoção do endpoint. Métodos de detalhes, histórico e catálogo de heróis permanecem candidatos não verificados. Confirmar interface, versão, parâmetros, termos e necessidade de chave antes de executar chamadas. Não usar endpoints antigos copiados de tutoriais como contrato confirmado.

## STRATZ

A [página oficial de API](https://stratz.com/api) aponta para o [explorador GraphQL](https://api.stratz.com/graphiql). O explorador retornou somente uma tela de carregamento na leitura automatizada. Não foi possível verificar o esquema, requisitos de token, limites ou termos detalhados nesta sessão. Não há query implementada nem endpoint de execução consolidado. Confirmar essas informações no portal oficial durante a POC, sem criar conta ou solicitar credenciais agora.

## Limitações de formato, patch e privacidade

`.dem` é uma extensão, não prova de validade. `.dem.bz2` adiciona um contêiner de compressão; isso não resolve a compatibilidade do conteúdo. Identificar assinatura e engine com a biblioteca selecionada, preservar metadados de build e detectar truncamento. Protobufs e propriedades de entidades podem mudar entre patches; tratar incompatibilidade explicitamente. Não foi estabelecida uma especificação oficial completa e estável de DEM do Dota nesta pesquisa.

Não foi encontrada evidência suficiente para garantir que o lobby específico do NQS+ seja indexado por qualquer API ou que todos os dados privados sejam registrados no replay. API sem resultado não prova que o replay esteja inválido. Falha de rede/autenticação não prova indisponibilidade da partida. Documentar esses resultados separadamente. Chat, voz e eventos pessoais que não atendam às métricas não devem ser coletados por padrão.

## Registro a completar na FASE 00A

Para cada fonte: URL/documento, data UTC da execução, tag/commit, SHA-256 de binário/entrada, versões transitivas, engine/build/patch observado, campos brutos e derivados, licença, status de consulta, tempo e memória. Guardar respostas privadas localmente, fora do Git. Seleção definitiva e compatibilidade ficam pendentes.
