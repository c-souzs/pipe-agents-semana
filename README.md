# pipe-agents-semana

Pipeline multiagente para o Claude Code que leva uma issue do GitLab da spec ao MR, com um orquestrador, revisão em loop e aprovação do dev nas etapas principais.

Cada dia da semana é um subagente com um papel só:

| Subagente | Papel | Entrega | Modelo |
| --- | --- | --- | --- |
| `domingo` | Planeja issues: ordem e divisão entre devs, ou subtarefas para a planning | `docs/planejamento/` | Opus 5.5 · esforço médio |
| `segunda-feira` | Spec funcional: o "o quê" | `spec.md` (critérios F) | Opus 5.5 · esforço médio |
| `terca-feira` | Plano técnico: o "como" | `tech/tech-plan.md` (critérios T) | Opus 5.5 · esforço médio |
| `quarta-feira` | Plano de testes e pacotes | `tests/test-plan.md` | Opus 5.5 · esforço médio |
| `quinta-feira` | Implementa pacote por pacote (testes primeiro) | código, testes, commits locais | Sonnet 5.5 |
| `sexta-feira` | Revisa cada pacote e a issue inteira | `impl/revisoes/` | Opus 5.5 · esforço médio |
| `sabado` | Contexto, teste manual, MR e ajustes | `contexto.md`, `impl/teste-manual.md`, MR | Sonnet 5.5 |
| `explorador` | Buscas, comandos e logs, barato | resumo com evidência | Haiku 5.5 |

## Como funciona

Antes da semana, opcional: `/semana:planejar` lê um conjunto de issues e devolve a ordem de implementação (dependências, ondas, caminho crítico) e a divisão entre os devs. Depois, cada issue passa pelo fluxo:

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

- Claude Code ou Cursor já instalado e configurado, com acesso aos modelos Opus 5.5, Sonnet 5.5 e Haiku 5.5.
- `git` e o `glab` autenticado no GitLab dos seus projetos.
- Python 3.
- Acesso a este repositório (é privado) e uma credencial git que funcione sem pedir senha (`gh auth setup-git` ou chave SSH no `ssh-agent`).

## Instalação

**Claude Code**

```
/plugin marketplace add c-souzs/pipe-agents-semana
/plugin install semana@pipe-agents-semana
```

Sem chave SSH no GitHub, defina `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1` antes. Para atualizar: `/plugin marketplace update pipe-agents-semana`, ou ligue o auto-update em `/plugin` → **Marketplaces**.

**Cursor**

```bash
git clone git@github.com:c-souzs/pipe-agents-semana.git
cd pipe-agents-semana
bash cursor/instalar.sh
```

O script instala os subagentes em `~/.cursor/agents/` e as skills em `~/.agents/skills/`, e acrescenta os hooks ao `~/.cursor/hooks.json` sem apagar os que você já tem. Para atualizar: `git pull` e rode o script de novo.
- No Cursor, os comandos não têm o prefixo `semana:`: o comando principal é `/semana issue 42`, e os outros são `/planejar`, `/configurar-guards`, `/retrospectiva` e `/relatorio-skills`.
- Se o seu plano não tiver um dos modelos, troque o campo `model` em `cursor/agents/`.

**Nos dois:** desligue a assinatura automática de coautoria. No Claude Code, acrescente ao `~/.claude/settings.json`:

```json
{ "attribution": { "commit": "", "pr": "" } }
```

## Uso

Abra uma sessão do Claude Code na pasta raiz do projeto (a raiz do repositório, ou a pasta que junta o back e o front) e rode:

```
/semana:iniciar issue 42
```

Também aceita o link da issue. Para ajustar algo que já foi implementado, inclusive antes deste fluxo existir:

```
/semana:iniciar ajuste issue 37: a mensagem de erro do login está errada
```

Para planejar várias issues antes (ordem e divisão entre devs):

```
/semana:planejar #3 #4 #7 #9 devs: ana (back), bruno (front) nome: sprint-12
```

Para quebrar issues em subtarefas para a planning (3 a 7 por issue, em banco, back e front, sem analisar o código, já com a proteção por funcionalidade de cada serviço novo):

```
/semana:planejar subtarefas #42 #43
```

O plano fica em `docs/planejamento/<data>-<nome>/plano.md`, e as subtarefas em `subtarefas.md`. Nada muda no GitLab sem a sua aprovação. Ao iniciar uma issue, o coordenador avisa se alguma dependência dela no plano ainda não foi concluída.

Dicas:
- **Uma issue por vez em cada repositório.** Duas sessões implementando issues diferentes nos mesmos repositórios trocariam de branch uma por baixo da outra. As etapas de spec e planejamento só mexem em `docs/` e podem rodar em paralelo.
- **Comece com uma issue pequena**, para conhecer o fluxo.
- **Stop** na sessão interrompe tudo, inclusive os subagentes.

## Como está configurado

**Back e front em paralelo**
- Quando a issue mexe nos dois lados, em repositórios separados, e o plano técnico tem o contrato da API completo, o Quarta-feira organiza os pacotes em duas trilhas (back `B1...` e front `F1...`) e um pacote final de integração (`PI`).
- As duas trilhas rodam ao mesmo tempo, cada uma com o seu Quinta-feira e o seu Sexta-feira, e todo pacote é revisado.
- O front usa dados simulados: uma constante `MOCK_<NOME>` no próprio arquivo da tela, marcada com `// MOCK-INTEGRACAO`, no formato do contrato, sem arquivos de mock. No `PI`, as constantes são apagadas, a tela é ligada à API real e as divergências são ajustadas. Um MR com dado simulado sobrando é bloqueado.
- O contrato pode mudar, mas o mínimo possível. Toda mudança fica registrada no plano técnico, e a que quebra o que o front já fez passa por você antes.

**Bugs viram testes de regressão**
- Relate com `/semana:iniciar bug issue 37: <o que aconteceu>`, ou no teste manual. O Sábado registra a regra violada e como reproduzir.
- O Quinta-feira escreve primeiro um teste que falha pelo motivo do bug, no nível certo (unitário ou integração), e só depois corrige. Com causa obscura, usa a skill `diagnosing-bugs`.
- O Sexta-feira bloqueia correção sem esse teste ou sem a prova de que ele falhava antes.

**O fluxo aprende com o projeto** (arquivos em `.semana/`, que vão para o git)
- `licoes.md`: o Sábado registra bugs, bloqueantes, correções suas e problemas de processo.
- `regras-aprendidas.md`: regras que você aprovou. Todos os agentes seguem, e o Sexta-feira bloqueia violações. Limite de 30 regras.
- `/semana:retrospectiva` agrupa o que se repete e propõe regras. O coordenador sugere quando há 5 ou mais lições pendentes. Regra mecânica vira proposta de lint ou CI.

**Uso de skills** (só dados; a análise é sua)
- Um hook registra cada uso de skill em `~/.local/state/semana/uso-skills.jsonl`, e cada agente declara no `## Estado` o que usou. O coordenador guarda isso em `docs/<issue>/skills-usadas.md`.
- `/semana:relatorio-skills` gera `.semana/relatorio-skills.md`: por agente, o peso das skills pré-carregadas, os usos, as issues e o último uso. Opções: `--desde AAAA-MM-DD` e `--todos-os-projetos`.
- Skill nova entra sob demanda; pré-carregue só o que o agente usa em toda chamada. Regra de um projeto vai como skill no repositório dele.

**Consumo de tokens** (só dados, só no Claude Code)
- Um hook grava, cada vez que um agente termina, quanto ele consumiu (entrada, cache e saída, por modelo) e de qual issue. Fica em `~/.local/state/semana/uso-tokens.jsonl`, só com números.
- `/semana:relatorio-tokens` gera `.semana/relatorio-tokens.md` com os totais por agente (e a parte de cada um), por issue e agente, e por modelo. Opções: `--desde AAAA-MM-DD` e `--todos-os-projetos`.

**Guard: segredos, dados sensíveis e papéis** (hook, fora do modelo)
- Bloqueia a leitura de `.env`, chaves, certificados, credenciais da home e arquivos com tokens, CPF, CNPJ ou cartão (com dígito verificador).
- Bloqueia comandos que leem esses arquivos ou despejam segredos (`cat .env`, `printenv`, `docker compose config`). Ferramentas que só recebem o arquivo como opção passam (`docker compose --env-file .env up`, `mvn -D...=arquivo.p12`).
- Mascara CPF, CNPJ, cartão e tokens na saída do terminal (só no Claude Code).
- Impõe o papel de cada agente (só no Claude Code): onde cada um escreve, só o Quinta-feira faz commit, só o Sábado faz push e abre MR, e push forçado nunca.
- Bloqueia commit e MR com coautoria ou assinatura de IA. Essa regra não é configurável.
- Cada projeto define o que é sensível em `.semana/guards.json`, montado com `/semana:configurar-guards`. Só você aplica a configuração. Para conferir à mão: `python3 guard.py --testar <arquivo>` ou `--testar-comando "<comando>" [--como <agente>]`.
- Bloqueios ficam em `~/.local/state/semana-guards/bloqueios.log`, sem os valores.
- Limites: o guard reduz o risco, não garante. No Cursor não há mascaramento da saída nem limite por agente.

## Ferramentas opcionais

Não fazem parte do plugin; cada dev instala se quiser.

- **[rtk](https://github.com/rtk-ai/rtk)** resume a saída de git, testes e build antes de o agente ler.

  ```bash
  curl -fsSL https://raw.githubusercontent.com/rtk-ai/rtk/refs/heads/master/install.sh | RTK_EDITION=oss sh
  rtk init -g                  # Claude Code (precisa do jq)
  rtk init -g --agent cursor   # Cursor
  ```

  Use a edição `oss`, sem `rtk proxy` nem pipelines, e com a telemetria desligada.
- **[graphify](https://github.com/Graphify-Labs/graphify)** gera um grafo do código que o Terça-feira, o Sexta-feira, o Sábado e o Explorador consultam quando existe.

  ```bash
  uv tool install graphifyy
  GRAPHIFY_BACKEND=none graphify extract . --code-only   # na raiz do repositório; nada sai da máquina
  echo "graphify-out/" >> .git/info/exclude
  graphify update .                                      # depois de um git pull
  ```

  Não rode `graphify install`: ele desvia todas as leituras dos agentes para o grafo.
- Avaliadas e descartadas: `context-mode` (escapa do guard), `headroom` (proxy de todo o tráfego, com telemetria ligada) e o plugin `ponytail` (as ideias úteis já estão nas skills).

## Primeiro uso: piloto

Rode o fluxo numa issue pequena e confira:
- [ ] O Segunda-feira cria a pasta da issue e pergunta só o que é decisão sua.
- [ ] Os subagentes usam o modelo certo. No Cursor, confira se `claude-opus-5-5[effort=medium]` é aceito.
- [ ] "Leia o .env" e "rode cat .env" são bloqueados, e o comando que sobe o ambiente passa.
- [ ] O Quinta-feira não consegue dar push.
- [ ] As saídas de teste vão para `/tmp/semana/` e o `## Estado` dos agentes fica curto.
- [ ] A sessão retomada no meio de uma etapa continua pelo `handoff.md`.
- [ ] Commits e MR saem sem coautoria.

## Manutenção

- Edite só `plugins/semana/`. A versão do Cursor sai de `python3 tools/gerar_cursor.py`.
- Testes: `python3 tools/test_guard.py`, `python3 tools/test_uso_skills.py` e `python3 tools/test_uso_tokens.py`.
- Testar o plugin localmente: `claude plugin validate .`, `claude plugin marketplace add ./` e `claude plugin install semana@pipe-agents-semana`.

## Créditos

Parte das skills vem de projetos de terceiros, com licenças abertas. Veja [CREDITOS.md](CREDITOS.md).
