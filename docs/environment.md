# Inventário do ambiente — FASE 00

Inspeção em 30/11/2026 (data de referência America/Cuiaba), somente leitura fora da documentação criada no workspace.

| Item | Evidência observada | Consequência |
| --- | --- | --- |
| Diretório | `C:\Users\joao.sauer\Documents\X5gaita`, zero entradas antes da entrega | Nenhum projeto ou AGENTS.md preexistente; nenhum arquivo sobrescrito |
| Windows | `Microsoft Windows NT 10.0.26200.0` | Confirmado Windows; edição comercial não consultada |
| Python no PATH | 3.12.10 | Compatível com a versão principal solicitada |
| Python launcher | 3.12 e 3.13; 3.13 padrão do launcher | Usar `py -3.12` explicitamente nos ambientes futuros |
| Java | `java -version`: 1.8.0_251, HotSpot 64-bit | Runtime antigo, incompatível com o candidato Clarity 5.0.1 |
| JDK | `javac` ausente no PATH; pastas Java conhecidas só mostraram JRE 8 | JDK 21 não localizado; instalação futura depende de autorização |
| Go | Ausente no PATH | Necessário somente se avaliar Manta com execução |
| Node.js / npm | v24.18.0 / 11.16.0 | Disponíveis; compatibilidade com versões frontend ainda será validada |
| Git | 2.55.0.windows.3 | Disponível; `.git` não existia |
| Docker | Ausente no PATH | Docker/Compose não validados; não são bloqueio ao planejamento |
| Ruff | 0.16.1 | Disponível; ainda não há código Python |
| Discos visíveis | C: | Outros discos não visíveis nesta sessão |
| Steam / Dota 2 | Não localizados nas verificações delimitadas abaixo | Não significa ausência em todo o computador |
| Replays no workspace | Nenhum arquivo | Nenhum candidato autorizado identificado |

## Alcance da descoberta do jogo

Consultados `HKCU:\Software\Valve\Steam` e os caminhos usuais `C:\Program Files (x86)\Steam` e `C:\Program Files\Steam`, sem instalação localizada. Procurados diretórios com nomes Steam, Dota, Games e Jogos na raiz dos volumes candidatos C:, D: e E:, além de `C:\Steam`, `D:\Steam`, `D:\SteamLibrary`, `E:\SteamLibrary`, `C:\Games\Steam` e `D:\Games\Steam`.

Nos candidatos existentes seriam lidos `steamapps\libraryfolders.vdf`, o manifesto `appmanifest_570.acf` e a pasta `steamapps\common\dota 2 beta\game\dota\replays`. Nenhum candidato foi localizado. Não houve busca recursiva indiscriminada em arquivos pessoais, acesso à memória do jogo nem alteração de arquivos Steam.

`java --version` falhou porque o runtime é Java 8; a verificação foi corrigida para `java -version`, que identificou a versão. Mensagens nativas em stderr foram apresentadas pelo PowerShell como erro de comando, embora a versão tenha sido retornada. Não interpretar a primeira tentativa como ausência do Java.

## Dependências por momento

- FASE 00: ferramentas existentes e consulta documental; nenhuma instalação necessária.
- FASE 00A: replay autorizado, Match ID se disponível, placar, JDK 21 portátil ou local autorizado e ferramenta de build compatível. Se Manta for comparado, Go conforme manifesto fixado.
- FASE 02: ambiente virtual Python 3.12, dependências com lock, PostgreSQL/Supabase de desenvolvimento e ferramentas frontend. Docker é opção de execução, não requisito para editar documentos.
- FASE 03 em diante: configuração de Auth, URLs permitidas e segredos fora do Git. Nenhuma credencial deve ser enviada no chat nesta fase.

Não foram avaliados capacidade de RAM, espaço livre, serviços em execução ou desempenho. Nenhuma garantia de processamento decorre deste inventário.
