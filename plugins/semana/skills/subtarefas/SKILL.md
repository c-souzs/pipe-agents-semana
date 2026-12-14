---
name: subtarefas
description: Quebra uma issue em poucas subtarefas para a planning (banco, back, front), só a partir do texto da issue, sem analisar o código — inclui a proteção por funcionalidade de cada serviço novo. Use quando o domingo for chamado no modo subtarefas.
---

# Subtarefas de uma issue

O objetivo é uma **primeira quebra para a planning**: o que provavelmente vai ser preciso fazer, em poucas subtarefas, para a equipe estimar e dividir. Não é o plano técnico: ele vem depois, no Terça-feira, e pode mudar essa quebra.

## Regras

- **Só a issue.** Leia a issue (descrição, critérios, comentários, imagens descritas) e imagine o que precisa ser feito. **Não analise o código** dos repositórios. Se a issue citar algo que já existe ("usar o cadastro atual de categorias"), use isso como dado.
- **De 3 a 7 subtarefas por issue.** Menos que 3 quase sempre esconde trabalho; mais que 7 é detalhe demais para a planning. Issue grande demais para 7: diga que vale dividir a issue, e sugira como.
- **Uma camada por subtarefa:** `[banco]`, `[back]` ou `[front]`. Use `[integração]` só para sistema externo e `[infra]` só para fila, job, variável de ambiente ou configuração de deploy que a issue pede.
- **Cada subtarefa:** um título no imperativo, que diz o que entrega ("Criar a tabela de categorias", não "Banco"), e uma linha com o essencial (campos principais, regra, tela). Testes fazem parte de cada subtarefa: não crie subtarefa só de teste, a não ser que a issue peça um teste específico (carga, integração com terceiro).
- **Ordem:** banco, depois back, depois front, respeitando o que depende do quê.
- **Suposições à vista:** o que você imaginou sem a issue dizer vai marcado `(suposição)`. Dúvida que muda a quebra vai em "Para confirmar na planning".

## Controle de acesso: funcionalidade, não perfil

Para **cada serviço ou endpoint novo**, pergunte: quem pode usar isso, e como o código vai saber?

Neste fluxo, o padrão é proteger serviços por **funcionalidade** (por exemplo, `@PreAuthorize` checando a funcionalidade), **nunca por perfil**. Então, para cada serviço novo:
1. **Precisa de uma funcionalidade nova?** Se a ação é nova (cadastrar, aprovar, exportar algo que ainda não existe), quase sempre sim. Inclua:
   - `[banco]` cadastrar a funcionalidade (nome sugerido em maiúsculas, como `CATEGORIA_CADASTRAR`) e associá-la aos perfis que a issue indica;
   - no `[back]` do serviço, "proteger com a funcionalidade `<NOME>`".
2. **Dá para usar uma que já existe?** Se a issue sugere que a ação é a mesma de algo existente (por exemplo, "quem já edita produto também edita a categoria"), não crie funcionalidade: escreva "proteger com a funcionalidade de <ação existente> (confirmar o nome)".
3. **Leitura pública ou sem controle?** Só se a issue disser. Sem isso, vá para "Para confirmar na planning".
4. **No front:** se a tela ou o botão só aparecem para quem tem a funcionalidade, diga isso na subtarefa `[front]`.

Se o projeto tiver outra regra de permissão (uma skill do projeto, o `CLAUDE.md` ou `.semana/regras-aprendidas.md`), siga a do projeto.

## Modelo

Grave em `docs/planejamento/<AAAA-MM-DD>-subtarefas-<nome>/subtarefas.md`. Se as issues fazem parte de um plano que já existe, grave na pasta desse plano, como `subtarefas.md`.

```markdown
# Subtarefas — <nome>

Primeira quebra para a planning, feita só a partir das issues, sem analisar o código. O plano técnico de cada issue pode mudar essa quebra.

## #42 — Cadastro de categorias de produto

- [ ] [banco] Criar a tabela de categorias — nome, descrição, ativo; nome único
- [ ] [banco] Cadastrar a funcionalidade `CATEGORIA_CADASTRAR` e associar aos perfis de administrador (suposição)
- [ ] [back] Implementar o serviço de cadastro e edição de categoria — validação de nome único; protegido pela funcionalidade `CATEGORIA_CADASTRAR`
- [ ] [back] Implementar a listagem de categorias com paginação — protegida pela funcionalidade de consulta de produtos (confirmar o nome)
- [ ] [front] Criar a tela de listagem e cadastro de categorias — botão de cadastro só para quem tem `CATEGORIA_CADASTRAR`
- [ ] [front] Adicionar a categoria no formulário de produto

**Para confirmar na planning**
- Quais perfis recebem `CATEGORIA_CADASTRAR`?
- Categoria pode ser excluída, ou só desativada?
```

No fim, uma linha de totais por camada (por exemplo, "banco 2 · back 2 · front 2"), para ajudar a dividir na planning.

## Mudanças no GitLab

Nada vai para o GitLab por padrão: o arquivo é para copiar na ferramenta de planning. Só se o dev aprovar, nas palavras dele, adicione a lista como comentário na issue (`glab issue note <iid> -R <projeto> -m "<lista>"`), exatamente como está no arquivo, sem assinatura de IA.
