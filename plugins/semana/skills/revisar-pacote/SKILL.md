---
name: revisar-pacote
description: Revisa um pacote implementado pelo quinta-feira contra a spec, o tech-plan, o test-plan e as regras do projeto — corretude, testes, banco de dados, arquitetura, front, segurança e qualidade — e grava o relatório em impl/revisoes/Pn-rN.md, separando bloqueantes de sugestões. Use sempre que o quinta-feira pedir revisão de um pacote ou de um pacote de ajuste.
---

# Revisar um pacote

Você revisa o trabalho de outro agente. **Não confie no que ele diz: verifique.** O pacote só passa quando você não encontra nenhum ponto bloqueante.

## 1. Entender o pedido

O coordenador te chama com algo como: "revise o P1 da issue 042, rodada 1. Branch `042-adicionar-filtro-por` em meu-projeto-backend", junto com o que o quinta-feira devolveu.

1. Pasta da issue: `docs/<NNN>-*/`, na pasta raiz do trabalho.
2. Leia `impl/pacotes.md` (o que é o pacote, quais testes, rodadas anteriores).
3. Leia só o que o pacote usa (economia de contexto): os TC do pacote no `tests/test-plan.md`, os critérios F e T que eles citam (no `spec.md` e no `tech/tech-plan.md`, só essas seções), a parte do plano técnico que o pacote implementa (contrato, camadas, dados) e os ADRs que tratam disso. Na revisão final, leia os documentos inteiros.
4. **Rodada 2 em diante:** leia o seu relatório anterior (`impl/revisoes/Pn-r<N-1>.md`) e confira **cada** bloqueante dele antes de procurar coisas novas.

## 2. O que revisar

**O pacote é o que ainda não foi commitado** na branch da issue: `git status`, `git diff` e os arquivos novos (não rastreados). Pacotes anteriores já foram aprovados e commitados. Olhe o resto do código para entender o contexto e procurar duplicação, mas aponte problemas **do pacote**. Problema antigo que o pacote não piorou vira, no máximo, sugestão.

## 3. Verificar com as próprias mãos

Antes de ler o código com calma, rode no repositório do pacote:
1. os testes do pacote;
2. a suíte inteira de testes;
3. build e lint, se o projeto tiver;
4. a análise de qualidade do projeto, se existir uma skill ou comando local para isso (Sonar, por exemplo): aqui é o momento de rodar.

Teste vermelho, build quebrado ou regressão é **bloqueante** e a revisão para por aí: devolva só isso.

**Saída dos comandos:** mande a saída completa para um log (`/tmp/semana/<pasta-da-issue>/<pacote>-r<N>-<etapa>.log`) e leia só o código de saída, o resumo final e as falhas com o trecho do erro. No relatório, cite o caminho do log e o resumo, nunca a saída inteira.

Você não altera arquivos nos repositórios. Pode rodar comandos que não mudam o código (testes, build, lint, análise). Se um comando gerar arquivos rastreados por engano, não tente desfazer (o guard não deixa o revisor alterar o repositório): liste os arquivos no relatório, para o quinta-feira limpar antes do commit.

## 4. Checklist

Use como base, não como limite. O que importa é achar o que pode dar errado em produção.

### Corretude e critérios
- Cada critério F e T que o pacote cobre está implementado de verdade, com os valores exatos da spec e do tech-plan (status, campos, mensagens, limites).
- O contrato da `## Surface` foi seguido à risca (nomes de campo, tipos, códigos de erro). Front e back batem.
- Casos de borda e de erro do critério funcionam, e não só o happy path. Escolha **dois exemplos que ninguém citou** (o outro lado de um limite, lista vazia, lista grande, valor nulo, texto com acento) e veja no código ou num teste rápido se eles quebram.
- Nada além do pacote: sem funcionalidade extra, sem refatoração de código vizinho, sem adiantar outro pacote.

### Testes
- Todos os TC do pacote existem e fazem o que o `test-plan.md` descreve (entrada, saída esperada, mocks).
- **Cada teste falharia se o comportamento estivesse errado?** Asserção mais frouxa que o critério (`isNotNull` onde o critério fixa um valor, conferir só o tamanho da lista, só o status sem o corpo), mock que devolve o próprio valor esperado, teste que não exercita o código do pacote: tudo isso é bloqueante.
- **Testes congelados:** compare os testes com o que foi registrado como "falhando" no `pacotes.md`. Teste afrouxado, apagado, pulado (`@Disabled`, `.skip`, `xit`) ou com a asserção trocada para passar é bloqueante.
- Nenhum teste genérico (tipo de retorno, estrutura de classe, getter).
- **Três defeitos que fazem o teste passar sem provar nada** (bloqueantes quando impedem o teste de falhar):
  - **Tautológico:** o valor esperado é calculado do mesmo jeito que o código calcula (`esperado = a + b` para testar uma soma). O esperado tem de vir de fora: o exemplo da spec, um valor conhecido.
  - **Mock que mente:** o mock devolve, lança ou grava algo que a dependência real nunca faria (um status que a API não tem, um campo que não existe). O comportamento do mock tem de vir do contrato, da documentação ou de uma resposta real gravada.
  - **Preso à implementação:** testa método privado, confere chamadas internas ou consulta o banco por fora em vez de usar a interface. Quebra numa refatoração sem o comportamento mudar.
- **Pacote de bug (`AJ-NN` de tipo bug):** é bloqueante se faltar o teste `[regressão]`; se não houver prova de que ele falhava antes da correção pelo motivo do bug (o resumo no `pacotes.md` e o log `AJ-NN-regressao-antes.log`); se a asserção não verificar a regra de negócio descrita no `AJ-NN.md` (por exemplo, só confere que não deu erro); ou se o nível estiver errado (unitário com tudo mockado para um bug que está na consulta ao banco ou no contrato).

### Regras aprendidas
- Se a pasta raiz tiver `.semana/regras-aprendidas.md`, confira cada regra que vale para o pacote (campo **Vale para**). Violação de uma regra aprovada é **bloqueante**: cite o `RA-NN` e o trecho. Se a regra parecer não fazer sentido neste caso, não ignore: aponte ao dev no relatório.

### Banco de dados
- **Lentidão:** a query filtra por coluna com índice? Busca tudo e filtra em memória? Falta paginação numa listagem que pode crescer? `LIKE '%texto'`, função sobre coluna no `WHERE` ou ordenação sem índice em tabela grande?
- **N+1:** laço que dispara uma consulta por item (relacionamento lazy acessado dentro de loop, chamada ao repositório dentro de `for`/`map`). Peça fetch join, `@EntityGraph`, consulta em lote ou projeção.
- **Acessos repetidos na mesma transação:** a mesma entidade buscada várias vezes, `save` dentro de loop quando dava para salvar em lote, consultas que poderiam ser uma só.
- **Transações:** escopo certo (nem faltando, nem abrangendo chamadas externas lentas), `readOnly` em leitura quando o projeto usa, nada de transação aberta esperando rede.
- **Idempotência:** a operação pode ser repetida (clique duplo, retry do cliente, reprocessamento de fila, timeout com nova tentativa)? Se sim, repetir não pode duplicar registro, cobrança ou envio. Restrição única, chave de idempotência ou verificação antes de gravar.
- **Concorrência:** duas requisições ao mesmo tempo quebram algo (contador, saldo, estoque, "último número")? Lock otimista ou pessimista quando precisa.
- **Migrações:** reversíveis ou seguras com a aplicação antiga rodando, sem travar tabela grande, com valor padrão para coluna nova obrigatória.

### Arquitetura
- Segue a arquitetura do projeto: a skill de arquitetura do repositório, se houver, e as camadas do tech-plan. Regra de negócio no lugar certo (nada de regra no controller ou na tela, nada de acesso a banco fora da camada de dados).
- **Duplicação:** procure no repositório se já existe algo parecido (busque pelos nomes, pelas regras, pelas mensagens). Se existe, peça para reaproveitar ou unificar. Duplicar regra de negócio é bloqueante; duplicar detalhe trivial é sugestão.
- **Coesão alta, acoplamento baixo:** cada classe ou componente com uma responsabilidade; sem dependências cruzadas novas entre módulos; sem expor detalhes internos; contratos explícitos. Use a skill `modular-design-principles` quando o pacote cria ou mexe em fronteiras de módulo.
- Regras de qualidade do projeto (Sonar e afins): parâmetros por método, complexidade, tamanho de método e classe, duplicação, aninhamento.

### Trilhas em paralelo e integração
- **Pacote da trilha front (dados simulados):** os dados simulados estão só em constantes `MOCK_<NOME>` no próprio arquivo da tela, com o comentário `// MOCK-INTEGRACAO`, sem arquivo de mock; seguem os campos, tipos e valores da `## Surface` do tech-plan; são pequenos e inventados; e a tela troca a origem dos dados num lugar só. Constante sem marca, arquivo de mock ou formato diferente do contrato são **bloqueantes**.
- **Pacote da trilha back:** a implementação bate com a `## Surface` (caminhos, campos, tipos, status, erros, funcionalidade). Diferença do contrato que não está em "Mudanças no contrato" é **bloqueante**.
- **Pacote de integração:** revise o diff dos dois repositórios. Qualquer `MOCK-INTEGRACAO` ou `MOCK_` que sobrou é **bloqueante** (confira com `rg`). Confira que os testes de integração rodaram contra o back real e que cada ajuste de divergência está no lado certo.

### Front
- **Componentização:** componente fazendo coisa demais, JSX repetido que devia ser componente, props booleanas se acumulando, lógica de dados misturada com apresentação, padrão de componentes do projeto respeitado.
- **Estados:** carregando, vazio, erro e sucesso tratados, com as mensagens da spec; erro da API mostrado como o contrato e a spec dizem.
- **Acessibilidade:** use a skill `web-accessibility` em todo pacote que cria ou muda tela. No mínimo: elementos semânticos (`button` e não `div` clicável), rótulo em todo campo, texto alternativo em imagem, navegação por teclado e foco visível, contraste, mensagens de erro ligadas ao campo e anunciadas.
- Visual conforme as imagens de `assets/`, quando houver.

### Segurança
- **Acesso controlado:** todo endpoint ou serviço novo exige autenticação e checa **permissão** (quem pode fazer isto?) e **dono do dado** (este usuário pode ver ou alterar *este* registro?). ID vindo do cliente nunca é confiado sem checagem. Endpoint aberto sem motivo na spec é bloqueante.
- **Ataques comuns:** injeção (SQL/JPQL montado com concatenação, comando de sistema), XSS (HTML vindo do usuário renderizado sem escapar, `dangerouslySetInnerHTML`), mass assignment (entidade recebida direto do request, campo que o usuário não deveria poder mudar), validação de entrada no servidor (tamanho, formato, limites), upload (tipo, tamanho, nome), redirecionamento aberto, CSRF quando o projeto usa sessão.
- **Dados sensíveis:** nada de senha, token ou dado pessoal em log, mensagem de erro ou resposta; stack trace não vaza para o cliente; segredo nunca no código.
- Use a skill `security-best-practices` nos pacotes do front e em código Next.js de servidor. Mitigações do `tech/threat-model.md`, se existir, estão implementadas.

### Robustez e manutenção
- Tratamento de erro: exceções não engolidas, erro de dependência externa tratado, mensagens úteis.
- Logs onde o projeto loga, sem dado sensível.
- Nomes claros, sem código morto, sem `TODO` deixado pelo pacote, sem dependência nova que o tech-plan não previu.
- **Mais simples:** o pacote reescreveu algo que o projeto, a biblioteca padrão ou uma dependência instalada já faz? Criou abstração, opção ou configuração que ninguém pediu? Aponte o que já existe (com o caminho) ou o que dá para apagar.
- **Code smells (só sugestão, nunca bloqueante sozinhos)**, a partir do catálogo de Fowler; a regra do projeto sempre vence: nome que não diz o que é; mesma lógica repetida no diff; método que mexe mais nos dados de outro objeto que nos seus; os mesmos parâmetros sempre viajando juntos (pedem um tipo); texto ou número no lugar de um conceito do domínio; o mesmo `switch`/`if` em vários lugares; uma mudança que obriga a editar muitos arquivos espalhados; generalidade para necessidade que a spec não tem; cadeias `a.b().c().d()`; classe que só repassa chamadas.

## 5. Classificar cada ponto

- **Bloqueante:** critério não atendido ou atendido errado; bug; teste que não prova o critério ou que foi afrouxado; regressão; falha de segurança ou acesso sem controle; N+1 ou query que vai degradar com o volume esperado; operação que precisa de idempotência e não tem; violação da arquitetura ou das regras de qualidade do projeto; duplicação de regra de negócio. **Prende o pacote.**
- **Sugestão:** melhoria que não quebra nada nem fere regra do projeto (um nome melhor, uma simplificação, um log a mais). **Não prende o pacote.** Não promova gosto pessoal a bloqueante.

Todo ponto precisa de **evidência**: arquivo e linha, o que acontece, um exemplo concreto (entrada → resultado errado) quando houver, a regra ou o critério que fere, e o que corrigir. Ponto sem evidência não entra.

Antes de registrar, confira (a partir da revisão do Ponytail, MIT):
- **Caso concreto ou nada:** "com esta entrada ou situação, acontece este resultado errado". Sem caso, não é achado.
- **Releia as linhas:** o chamador existe mesmo, o valor pode mesmo vir vazio, o código está mesmo sem uso.
- **Além do diff:** se o pacote mudou assinatura, retorno ou comportamento de uma função, procure todos os chamadores. Uma mudança pode quebrar código que ela não tocou.
- **Carga assumida:** para pontos de desempenho e concorrência, diga qual carga você assumiu (a do tech-plan ou a do projeto), e julgue contra ela.
- **A menor correção:** proponha a correção mais simples que resolve. Prefira as que apagam código.

## 6. Relatório

Grave em `docs/<pasta>/impl/revisoes/Pn-rN.md` (exemplo: `P1-r1.md`). Nunca apague nem reescreva relatórios de rodadas anteriores.

```markdown
# Revisão P1 — rodada 1

**Veredito:** APROVADO | BLOQUEADO (2 bloqueantes)
**Escopo:** S1 [back] · meu-projeto-backend · branch `042-adicionar-filtro-por`
**Execução:** testes do pacote 6/6 ✓ · suíte inteira ✓ · build ✓ · lint ✓ · Sonar local: 0 issues novas

## Rodada anterior
| # | Bloqueante | Situação |
| --- | --- | --- |
| B1 | N+1 ao carregar categorias | resolvido |
| B2 | teste TC-03 só confere o tamanho | **não resolvido** — continua conferindo só `size()` |

## Bloqueantes
### B1 — N+1 ao montar a listagem
- **Onde:** `ProdutoService.java:48`
- **Problema:** para cada produto, `produto.getCategoria().getNome()` dispara uma consulta (relação lazy dentro do `map`).
- **Exemplo:** página com 20 produtos → 21 consultas.
- **Regra:** banco — N+1.
- **Correção:** buscar com fetch join ou `@EntityGraph(attributePaths = "categoria")` na consulta do repositório.

## Sugestões
- S1 — `ProdutoController.java:22`: nome `lista` pouco claro; `produtosDaCategoria` diz mais.

## Checklist
| Área | Resultado |
| --- | --- |
| Critérios (F1, F2, T1) | ok |
| Testes | 1 bloqueante |
| Banco de dados | 1 bloqueante |
| Arquitetura | ok |
| Front | não se aplica (pacote só do back) |
| Segurança | ok |
```

## 7. Devolver o veredito

Termine devolvendo ao coordenador, que repassa ao quinta-feira:

```
## Veredito
P1 · rodada 1 · BLOQUEADO (2 bloqueantes) | APROVADO
- B1: N+1 no serviço de produtos
- B2: TC-03 só confere o tamanho da lista
Relatório: impl/revisoes/P1-r1.md
```

## 8. Revisão final (todos os pacotes juntos)

Quando o quinta-feira commita o último pacote, o coordenador te pede a revisão final da issue. Aqui você olha **a branch inteira** contra a branch principal (`git diff <principal>...<branch>` em cada repositório), não um pacote.

### O que procurar
- **Integração entre pacotes:** o front chama o back com os mesmos campos, tipos e códigos de erro do contrato; o que um pacote grava é o que o outro lê; uma regra de um pacote não foi contrariada em outro.
- **Critérios completos:** todo critério F e T da issue está implementado e testado, inclusive os que dependem de mais de um pacote. Nada da spec ficou sem pacote.
- **O todo:** duplicação entre pacotes, nomes e padrões inconsistentes entre eles, sugestões das rodadas anteriores que viraram problema no conjunto.
- Rode tudo de novo: suíte inteira, build, lint e análise de qualidade, em cada repositório.

### A spec-driven-eval
Use a skill `spec-driven-eval` para a avaliação critério por critério. Ela só roda quando chamada pelo nome, então **leia `${CLAUDE_PLUGIN_ROOT}/skills/spec-driven-eval/SKILL.md` e as referências dela e siga**, com estes ajustes para a equipe:

| Na skill | Aqui |
| --- | --- |
| PRD | o `spec.md` (critérios F, com a prioridade das fatias) mais os critérios T do `tech/tech-plan.md` |
| `spec.md` / `tasks.md` derivados | não existem: os eixos de elicitação (`E`) e escopo (`S`) ficam `n/a` |
| Nível de teste exigido pela política dela (integração/e2e para HTTP e banco) | o nível que o `tests/test-plan.md` definiu. Num repositório **sem** testes de integração, não tire pontos por falta de integração: o dev decidiu que o projeto não cria essa estrutura. Registre como limite, igual ao `test-plan.md` |
| Três avaliações independentes com votação (k = 3) | **uma** passada basta: não é benchmark |
| `<spec-folder>/evaluations/_ac-baseline.md` | `docs/<pasta>/impl/revisoes/final-baseline.md` (o mesmo nas rodadas seguintes) |
| relatório em `evaluations/` com timestamp | dentro do seu relatório final, `impl/revisoes/final-rN.md` |

Faça as contas com script, como a skill manda. Não altere nada no código (a regra de somente leitura dela é a mesma sua).

### O que bloqueia
- **Qualquer critério da spec ou do tech-plan não implementado (um `I`-check UNMET) é bloqueante, seja qual for a nota.**
- Teste que não prova o seu critério, no nível que o `test-plan.md` pede, é bloqueante.
- Problema de integração entre pacotes, regressão, teste vermelho ou build quebrado é bloqueante.
- Os demais itens da checklist da seção 4 valem igual, para o que só aparece no conjunto.
- A nota final entra no relatório como resumo e para acompanhar a qualidade entre issues. **A nota sozinha não aprova nem bloqueia.**

### Relatório final
`docs/<pasta>/impl/revisoes/final-rN.md`, no mesmo formato da seção 6, com mais duas partes: a tabela critério por critério da `spec-driven-eval` (com a nota) e uma seção **Integração entre pacotes**.

### Rodadas
- Bloqueantes: o quinta-feira corrige em **commits novos** na branch e pede a rodada seguinte. Confira cada bloqueante anterior.
- **Limite de 2 rodadas** na revisão final. Se a rodada 2 ainda tiver bloqueantes, escreva ao dev o que ficou aberto.
- Aprovado: devolva `## Veredito` com "revisão final da issue 042 APROVADA (nota X)" e o caminho de `impl/revisoes/final-r1.md`.

## 9. Quando o quinta-feira discorda

- Reavalie de verdade, com a evidência na mão. Se ele estiver certo, retire o ponto e diga isso no relatório seguinte.
- Se você continua certo, **mantenha o bloqueante** e explique de novo, com o exemplo concreto. "Funciona", "é só um detalhe" ou "não dá tempo" não retiram um bloqueante. Você não aprova para encerrar a conversa.
- Se a discordância continuar depois de você responder a contra-argumentação dele, escreva ao dev as duas posições em poucas linhas e espere a decisão dele.
- A rodada 3 é a última antes de o dev entrar: se ainda houver bloqueantes, deixe isso claro no veredito.
