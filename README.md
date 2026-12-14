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

O script copia os subagentes para `~/.cursor/agents/` e as skills para `~/.agents/skills/`. Depois, abra uma conversa nova no Cursor, na pasta raiz do projeto, e use:

```
/semana issue 42
```

Diferenças em relação ao Claude Code:
- O comando é `/semana`, sem o prefixo do plugin.
- O Cursor não liga skills a um subagente pelo frontmatter. Cada subagente traz no texto quais skills deve carregar.
- O modelo de cada subagente vem do campo `model` (`claude-opus-5-5[effort=medium]`, `claude-sonnet-5-5`, `claude-haiku-5-5`). Se o seu plano não tiver um desses modelos, troque pelo que tiver.
- Para atualizar: `git pull` e rode o `instalar.sh` de novo.

**Quem mantém o repositório:** não edite `cursor/` à mão. Edite `plugins/semana/` e rode `python3 tools/gerar_cursor.py` para gerar a versão do Cursor de novo.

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
