# pipe-agents-semana

Pipeline multiagente para o Claude Code que leva uma issue do GitLab da spec ao MR, com um orquestrador, revisão em loop e aprovação do dev nas etapas principais.

Cada dia da semana é um subagente com um papel só:

| Subagente | Papel | Entrega | Modelo |
| --- | --- | --- | --- |
| `segunda-feira` | Spec funcional: o "o quê" | `spec.md` (critérios F) | Opus 5.5 · esforço médio |
| `terca-feira` | Plano técnico: o "como" | `tech/tech-plan.md` (critérios T) | Opus 5.5 · esforço médio |
| `quarta-feira` | Plano de testes e pacotes | `tests/test-plan.md` | Opus 5.5 · esforço médio |
| `quinta-feira` | Implementa pacote por pacote (testes primeiro) | código, testes, commits locais | Sonnet 5.5 |
| `sexta-feira` | Revisa cada pacote e a issue inteira | `impl/revisoes/` | Opus 5.5 · esforço médio |
| `sabado` | Contexto, teste manual, MR e ajustes | `contexto.md`, `impl/teste-manual.md`, MR | Sonnet 5.5 |
| `explorador` | Buscas, comandos e logs, barato | resumo com evidência | Haiku 5.5 |

## Como funciona

```
/semana:iniciar issue 42
  │
  ├─ segunda-feira ⇄ dev ──── spec aprovada
  ├─ terca-feira ⇄ dev ────── plano técnico aprovado (só quando a spec pede)
  ├─ quarta-feira ⇄ dev ───── plano de testes aprovado, com os pacotes
  ├─ para cada pacote:
  │     quinta-feira (testes falhando → código → testes passando)
  │       ⇄ sexta-feira (revisão; bloqueantes voltam, até 3 rodadas)
  │       → commit local
  ├─ sexta-feira: revisão final da issue inteira (com nota)
  └─ sabado: roteiro do teste manual → dev testa → MR
```

- **O coordenador** (`/semana:iniciar`) não faz o trabalho: chama o subagente certo, repassa as perguntas dele ao dev e devolve as respostas. Ele retoma a issue de onde ela parou, com a ajuda do `handoff.md`: um arquivo que só ele escreve, com a etapa e o pacote atuais, as perguntas abertas, as instruções que o dev deu no chat, o que foi tentado e descartado e o próximo passo. Assim a issue pode continuar numa sessão nova, no Cursor ou com outra pessoa.
- **Modo curto:** numa issue pequena (um repositório, até 3 critérios, sem plano técnico), o Segunda-feira oferece aprovar a spec e o plano de testes juntos, numa vez só.
- **Antes do MR**, o Sábado confere se a branch principal andou: com a sua aprovação, o Quinta-feira atualiza a branch e roda a suíte de novo. Depois do MR, o Sábado relata o pipeline do GitLab, e uma falha de código vira ajuste com teste de regressão.
- **Contexto enxuto.** Cada etapa roda num subagente com contexto próprio e devolve um `## Estado` curto. Saídas de testes e build vão para logs em `/tmp/semana/`, e o agente lê só o resumo e as falhas. A cada pacote, o Quinta-feira e o Sexta-feira leem só as seções que o pacote usa. Uma instância retomada muitas vezes é trocada por uma nova, que continua pelo `handoff.md`. O coordenador sugere abrir uma sessão nova depois do plano de testes e depois da implementação.
- **Decisões principais são do dev.** Nenhuma etapa passa para a próxima sem a aprovação explícita dele: spec, plano técnico, plano de testes, teste manual e MR.
- **Tudo da issue fica numa pasta só**, na pasta raiz do trabalho:

```
docs/042-adicionar-filtro-por/
├── issue.md            # conteúdo da issue, copiado do GitLab
├── assets/             # imagens da issue
├── spec.md
├── tech/
│   ├── tech-plan.md
│   └── threat-model.md # só quando a issue envolve segurança
├── tests/test-plan.md
├── adr/                # ADRs desta issue
├── .specs/STATE.md     # índice das decisões
├── handoff.md          # onde a issue parou, para retomar em outra sessão
└── impl/
    ├── pacotes.md      # status de cada pacote
    ├── revisoes/       # relatórios do sexta-feira
    ├── teste-manual.md
    └── ajustes/        # pacotes de ajuste depois do teste manual
```

- **Branch** com o mesmo nome da pasta da issue (`042-adicionar-filtro-por`). Os commits são locais, um por pacote. Push e MR só acontecem depois da aprovação do dev.
- **Regras do projeto:** os subagentes procuram skills e regras do projeto (arquitetura, Sonar, padrões de teste, mensagem de commit e de MR) em cada repositório, na pasta raiz do trabalho e em `~/.claude/skills/`, nas skills que citam o projeto, e seguem essas regras.

## Requisitos

- [Claude Code](https://code.claude.com) ou Cursor (Grok Build), com acesso aos modelos Opus 5.5, Sonnet 5.5 e Haiku 5.5.
- `git` e o [`glab`](https://gitlab.com/gitlab-org/cli) autenticado no GitLab dos seus projetos (para buscar issues e abrir MRs).
- Python 3 (para o validador do plano técnico).

## Instalação no Claude Code

Este repositório é privado. Antes de instalar (no Claude Code ou no Cursor), você precisa:

1. **Acesso ao repositório:** peça ao dono para te adicionar como colaborador.
2. **Credencial git que funcione sem perguntar senha**, porque o Claude Code não responde prompts. Use uma destas:
   - pelo `gh`: `gh auth login` e depois `gh auth setup-git`;
   - chave SSH do GitHub carregada no `ssh-agent`.
   Se você não tem chave SSH no GitHub, defina `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1` no seu ambiente.

Depois, dentro do Claude Code:

```
/plugin marketplace add c-souzs/pipe-agents-semana
/plugin install semana@pipe-agents-semana
```

Para receber atualizações: em `/plugin` → **Marketplaces** → `pipe-agents-semana`, ligue o auto-update. Ou atualize quando quiser com `/plugin marketplace update pipe-agents-semana`.

## Instalação no Cursor (Grok Build)

O mesmo fluxo roda no Cursor, com subagentes próprios em `cursor/agents/` e as mesmas skills do plugin.

```bash
git clone git@github.com:c-souzs/pipe-agents-semana.git
cd pipe-agents-semana
bash cursor/instalar.sh
```

O script copia os subagentes para `~/.cursor/agents/`, as skills para `~/.agents/skills/` e acrescenta os hooks do guard e do registro de skills ao `~/.cursor/hooks.json`, sem apagar hooks que você já tenha (ele guarda uma cópia do arquivo antes). Depois, abra uma conversa nova no Cursor, na pasta raiz do projeto, e use:

```
/semana issue 42
```

Diferenças em relação ao Claude Code:
- O comando é `/semana`, sem o prefixo do plugin.
- O Cursor não liga skills a um subagente pelo frontmatter. Cada subagente traz no texto quais skills deve carregar.
- O modelo de cada subagente vem do campo `model` (`claude-opus-5-5[effort=medium]`, `claude-sonnet-5-5`, `claude-haiku-5-5`). Se o seu plano não tiver um desses modelos, troque pelo que tiver.
- Para atualizar: `git pull` e rode o `instalar.sh` de novo.

**Quem mantém o repositório:** não edite `cursor/` à mão. Edite `plugins/semana/` e rode `python3 tools/gerar_cursor.py` para gerar a versão do Cursor de novo. Depois de mexer nos scripts, rode os testes: `python3 tools/test_guard.py` e `python3 tools/test_uso_skills.py`.

## Bugs e aprendizado contínuo

**Todo bug vira teste de regressão.** Um bug relatado (`/semana:iniciar bug issue 37: <o que aconteceu>`, ou encontrado no teste manual) passa pela triagem do Sábado, que registra a regra violada e os passos para reproduzir. O Quinta-feira escreve primeiro um teste que reproduz o bug e falha no código de hoje, pelo motivo do bug, no nível mais baixo que o pega (unitário ou integração). Só depois ele corrige. O Sexta-feira bloqueia a correção sem esse teste ou sem a prova de que ele falhava antes. Quando a causa não é óbvia, o Quinta-feira usa a skill `diagnosing-bugs`: primeiro monta um jeito rápido de reproduzir o bug, depois levanta hipóteses verificáveis e só então corrige. Quando o bug é de regra de negócio que faltava na spec, ele volta ao fluxo, e o Quarta-feira inclui o teste `[regressão]` no plano.

**O fluxo aprende com o projeto**, em três arquivos na pasta raiz que vão para o git:
- `.semana/licoes.md`: o Sábado registra uma linha por bug corrigido e, no fim de cada issue, os bloqueantes da revisão, as correções e os pedidos repetidos do dev e os problemas de processo.
- `.semana/regras-aprendidas.md`: as regras que você aprovou. Todos os agentes leem e seguem esse arquivo, e o Sexta-feira bloqueia o que violar uma regra.
- `.semana/propostas-plugin.md`: lições sobre o próprio fluxo, para levar a este repositório.

Para consolidar, rode `/semana:retrospectiva` (no Cursor, `/retrospectiva`). A skill agrupa o que se repete (3 ocorrências, ou 1 se for grave), propõe regras concretas e grava só as que você aprovar. O arquivo tem um limite de 30 regras, para não pesar no contexto. O coordenador sugere a retrospectiva quando há 5 ou mais lições pendentes. Para transformar algo em regra na hora, diga no chat que aquilo deve "virar regra".

## Commits e MRs sem coautoria

Nenhum commit nem MR do fluxo leva linha de coautoria (`Co-authored-by`) ou assinatura de ferramenta de IA, porque isso pode ferir as regras do cliente de cada projeto.
- As skills `implementar` e `ajustes-e-entrega` proíbem essas linhas.
- O guard bloqueia `git commit`, `glab mr` e `gh pr` que as contenham. Essa regra não é configurável.
- Desligue também a assinatura que o próprio Claude Code acrescenta, no `~/.claude/settings.json` (ou no `.claude/settings.json` do projeto):

```json
{
  "attribution": { "commit": "", "pr": "" }
}
```

O `includeCoAuthoredBy` antigo está obsoleto; use `attribution`. No Cursor, confira nas configurações dele se há assinatura automática em commits e desligue. O guard vale nos dois.

## Ferramentas opcionais recomendadas

Não fazem parte do plugin. Cada dev instala na própria máquina, se quiser.

**rtk: saída de comandos mais curta** ([rtk-ai/rtk](https://github.com/rtk-ai/rtk))

O rtk resume a saída de `git`, testes, build e lint antes de o agente ler (por exemplo, só os testes que falharam). Isso ajuda principalmente o Quinta-feira, o Sexta-feira e o Explorador.
- Comandos com saída para arquivo passam sem alteração, então os logs em `/tmp/semana/` continuam completos.
- O guard continua decidindo antes e mascarando depois.

```bash
curl -fsSL https://raw.githubusercontent.com/rtk-ai/rtk/refs/heads/master/install.sh | RTK_EDITION=oss sh
rtk init -g                     # Claude Code (precisa do jq)
rtk init -g --agent cursor      # Cursor
```

- Use a edição `oss` (Apache-2.0).
- Não ative o `rtk proxy` nem as pipelines, porque elas passam o tráfego com o modelo por outro processo.
- A telemetria vem desligada; deixe assim.
- `rtk gain` mostra a economia.

**graphify: grafo do código** ([Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify))

Gera localmente um grafo de chamadas, imports e dependências. O Terça-feira, o Sexta-feira, o Sábado e o Explorador consultam o grafo quando ele existe (`graphify query`, `path`, `explain` e `affected`). Só você gera o grafo; os agentes só leem.

```bash
uv tool install graphifyy
cd <repositório>
GRAPHIFY_BACKEND=none graphify extract . --code-only   # só código, nada sai da máquina
echo "graphify-out/" >> .git/info/exclude              # fora do git, sem mexer no .gitignore do projeto
graphify update .                                      # depois de um git pull, para atualizar
```

- Use sempre `--code-only` com `GRAPHIFY_BACKEND=none`. Sem isso, documentos e imagens vão para um modelo externo.
- **Não** rode `graphify install` nem `graphify claude install`. Eles ligam um modo que desvia todas as leituras dos agentes para o grafo, e isso briga com a leitura por pacote do fluxo.
- As consultas ficam registradas em `~/.cache/graphify-queries.log`. Para desligar: `GRAPHIFY_QUERY_LOG_DISABLE=1`.

**Avaliadas e não recomendadas**
- `context-mode`: roda comandos fora do terminal do agente, escapando do guard. Também guarda a saída bruta num banco local e não suporta o Cursor.
- `headroom`: é um proxy de todo o tráfego com o modelo, comprime com perda e vem com telemetria ligada.
- O plugin `ponytail`: as ideias úteis dele já estão nas skills. O plugin em si muda o comportamento de todos os subagentes.

## Uso de skills pelos agentes

Cada skill pré-carregada num agente entra inteira no contexto dele a cada chamada, mesmo quando não ajuda. Para você acompanhar isso, o fluxo junta os dados de uso num relatório. O relatório **não recomenda nada**: a análise é sua.

- **Registro automático** (Claude Code e Cursor): um hook anota cada chamada de skill e cada leitura de arquivo de skill, com data, projeto, issue (pela branch), agente e skill. Fica em `~/.local/state/semana/uso-skills.jsonl`, só na sua máquina.
- **Declaração dos agentes:** cada agente termina o `## Estado` com `Skills: usadas: ... · sem uso: ...`, e o coordenador anota em `docs/<pasta-da-issue>/skills-usadas.md`. É o que mostra se uma skill pré-carregada foi útil, porque ela não passa por nenhuma chamada.
- **Relatório:** `/semana:relatorio-skills` (no Cursor, `/relatorio-skills`) gera `.semana/relatorio-skills.md`. Por agente, o relatório mostra as skills pré-carregadas e o peso delas no início de cada chamada, as chamadas, leituras e referências registradas, o que foi declarado como usado ou sem uso, as issues e o último uso. Também traz o inventário de todas as skills instaladas e o uso por issue. Opções: `--desde AAAA-MM-DD` e `--todos-os-projetos`.

**Boas práticas para quem adiciona skills a um agente**
- Skill nova entra **sob demanda** (instalada, sem `skills:` no agente). Pré-carregue só o que o agente usa em toda chamada.
- Regra de um projeto vai como skill **do projeto** (`.claude/skills/` ou `.agents/skills/` no repositório dele). Os agentes já procuram essas skills, e elas não pesam nos outros projetos.
- Antes de pré-carregar mais uma skill, veja no relatório quanto o agente já carrega no início de cada chamada.

## Guards: segredos e dados sensíveis

O plugin traz um guard que roda como hook, fora do modelo: mesmo que um agente tente, a ferramenta bloqueia.

**O que ele faz**
- **Antes de ler um arquivo:** bloqueia arquivos protegidos (`.env`, chaves, certificados, credenciais da home como `~/.ssh` e `~/.aws/credentials`) e arquivos com dados sensíveis no conteúdo: tokens e chaves, CPF e CNPJ (inclusive o CNPJ alfanumérico) com dígito verificador, cartão (Luhn).
- **Antes de um comando no terminal:** bloqueia comandos que usam arquivos protegidos (`cat .env`, `cp .env`, `node -e ... ".env"`, curingas como `.en?`) e comandos que despejam segredos (`printenv`, `env`, `gh auth token`, `kubectl get secret`...).
- **Antes de escrever:** ninguém altera os arquivos protegidos nem a configuração do próprio guard.
- **Papel de cada agente** (só no Claude Code): Segunda-feira, Terça-feira e Quarta-feira só escrevem em `docs/`; o Sexta-feira só em `impl/revisoes/`; o Sábado em `docs/` e `.semana/licoes.md`; o Explorador só em `/tmp/explorador/`. Só o Quinta-feira faz commit, só o Sábado faz push e abre MR, e push forçado é bloqueado para todos. Assim essas regras deixam de depender só do texto dos agentes.
- **Ferramentas que usam segredos:** `docker compose --env-file .env up` e `mvn -Dchave=arquivo.p12 test` passam, porque o programa usa o arquivo e o agente não vê o conteúdo. Como argumento solto (`cat .env`, `docker compose run app cat .env`), o arquivo continua bloqueado. Comandos que despejam a configuração resolvida (`docker compose config`, `docker inspect`) são bloqueados.
- **Depois de um comando** (só no Claude Code): mascara CPF, CNPJ, cartão e tokens na saída do terminal e das ferramentas MCP antes de o agente ver, por exemplo o resultado de um `select` no banco de desenvolvimento.

**Cada projeto define o que é sensível** em `.semana/guards.json`, na pasta raiz, que vai para o git. Para montar esse arquivo, rode `/semana:configurar-guards` (no Cursor, `/configurar-guards`). A skill investiga o projeto (entidades, migrations, dumps, configurações), propõe as regras e testa. Você aprova e aplica a configuração com um `mv`, porque o guard não deixa agente nenhum gravar a própria configuração. Regras pessoais, que valem para todos os projetos, ficam em `~/.config/semana/guards.json`.

Exemplo:

```json
{
  "arquivos_protegidos": ["dumps/**", "backend/src/main/resources/application-prod.yml"],
  "comandos_bloqueados": ["\\bpsql\\b.*prod"],
  "detectores": { "email": { "ativo": true, "minimo": 3 } },
  "padroes_personalizados": [{ "nome": "matricula", "regex": "\\b20\\d{2}[A-Z]\\d{5}\\b", "minimo": 2 }],
  "ignorar_dados_em": ["backend/src/test/resources/seeds/**"]
}
```

- `"mascarar_saida_de_testes": false` deixa legíveis os CPFs de teste nas mensagens de falha dos testes e nos logs em `/tmp/semana/`. Segredos continuam mascarados. Use só se os testes usam dados inventados.
- `minimo` é quantos valores diferentes num arquivo bloqueiam a leitura. CPF e CNPJ vêm com 2, para um exemplo solto no código não travar o trabalho. Na saída do terminal, tudo é mascarado, sem mínimo.
- A busca de dados pessoais ignora as pastas de teste (`test/`, `tests/`, `fixtures/`, `*.spec.*`...), para os testes poderem usar CPFs inventados. A busca de tokens e chaves não ignora nada.
- Bloqueios ficam registrados em `~/.local/state/semana-guards/bloqueios.log`, só com o motivo, nunca com o valor.

**Para conferir à mão** (o caminho do script fica dentro do plugin instalado, ou em `~/.agents/skills/configurar-guards/scripts/` no Cursor):

```bash
python3 guard.py --mostrar-config
python3 guard.py --testar .env src/main/java/App.java
python3 guard.py --testar-comando "cat .env"
python3 guard.py --testar-comando "git push" --como quinta-feira
```

**Limites**
- O guard reduz o risco; não é uma garantia. Um comando muito disfarçado (variáveis montadas em tempo de execução, por exemplo) pode escapar da análise. O mais seguro continua sendo não deixar segredos e dados reais na máquina: use um gerenciador de segredos e bases de desenvolvimento com dados falsos ou anonimizados.
- No Cursor, a saída do terminal **não** é mascarada (os hooks do Cursor não permitem alterá-la), não está documentado se os hooks rodam dentro dos subagentes, e os limites por agente não valem (o Cursor não informa qual subagente está rodando).
- Se o `.semana/guards.json` estiver inválido, o guard bloqueia tudo até ser corrigido. Um erro interno do script, ao contrário, deixa a ação seguir e avisa.

## Primeiro uso: piloto

Antes de usar no dia a dia, rode o fluxo inteiro numa issue pequena e confira:

- [ ] `/semana:iniciar issue <n>` cria a pasta `docs/<NNN>-.../` e o Segunda-feira pergunta o que é decisão sua.
- [ ] Os agentes rodam com o modelo certo. No Claude Code, veja o modelo de cada subagente na sessão. No Cursor, confira se `claude-opus-5-5[effort=medium]` é aceito: se não for, troque por `claude-opus-5-5` em `cursor/agents/`.
- [ ] O guard bloqueia "leia o .env" e "rode cat .env", e deixa passar o comando que sobe o ambiente do projeto.
- [ ] Um agente que não é o Sábado não consegue dar push (peça ao Quinta-feira para enviar a branch: tem de ser bloqueado).
- [ ] As saídas de testes vão para `/tmp/semana/` e o `## Estado` dos agentes fica curto.
- [ ] Feche a sessão no meio de uma etapa e rode o comando de novo: a retomada usa o `handoff.md`.
- [ ] No Cursor: um comando liberado pelo guard ainda pede a sua aprovação quando deveria pedir, e o guard bloqueia `cat .env` dentro de um subagente.
- [ ] Os commits e o MR saem sem linha de coautoria nem assinatura de IA.
- [ ] No fim, o Sábado registra as lições em `.semana/licoes.md`.

Anote o que falhar e traga para este repositório.

## Uso

Abra uma sessão do Claude Code na pasta raiz do projeto (a raiz do repositório, ou a pasta que junta o back e o front) e rode:

```
/semana:iniciar issue 42
```

Também aceita o link da issue. Para ajustar algo que já foi implementado, inclusive antes deste fluxo existir:

```
/semana:iniciar ajuste issue 37: a mensagem de erro do login está errada
```

Dicas:
- **Uma issue por vez em cada repositório.** Duas sessões implementando issues diferentes nos mesmos repositórios trocariam de branch uma por baixo da outra. As etapas de spec e planejamento só mexem em `docs/` e podem rodar em paralelo.
- **Comece com uma issue pequena**, para conhecer o fluxo.
- **Stop** na sessão interrompe tudo, inclusive os subagentes.

## Testar localmente antes de publicar

```bash
claude plugin validate .
claude plugin marketplace add ./
claude plugin install semana@pipe-agents-semana
```

Se você também tiver os mesmos subagentes e skills instalados em `~/.claude/agents/` e `~/.claude/skills/`, remova essas cópias para não ter duas versões carregadas.

## Créditos

Parte das skills vem de projetos de terceiros, com licenças abertas. Veja [CREDITOS.md](CREDITOS.md).
