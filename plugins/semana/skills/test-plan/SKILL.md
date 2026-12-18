---
name: test-plan
description: Escreve o plano de testes (tests/test-plan.md) de uma issue a partir do spec.md e do tech/tech-plan.md — um ou mais testes para cada critério F e T, com tipo, repositório, cenário e resultado esperado. Analisa cada repositório para decidir se entram testes de integração. Use sempre que for planejar os testes de uma issue.
---

# Plano de testes

O plano diz **quais testes** provam que a issue está pronta. Quem escreve o código dos testes é o implementador, antes do código de produção (TDD). O plano precisa ser claro o bastante para ele escrever cada teste sem perguntar nada.

Arquivo: `docs/<NNN>-<palavras>/tests/test-plan.md`, na pasta da issue.

## 1. Ler as fontes

1. `spec.md`: critérios funcionais **F1, F2...**, regras de negócio, casos de borda. Precisa estar **Aprovada**, exceto no **modo curto**, quando o dev escolheu aprovar a spec e o plano juntos (o coordenador avisa).
2. `tech/tech-plan.md` (se existir): critérios técnicos **T1 [back], T2 [front]...**, contrato da API em `## Surface`, mudanças em `## Shape`, regras em `## Project rules`. Precisa estar aprovado. Se a spec diz que não precisa do Terça-feira, não existe `tech/`, e você trabalha só com os critérios F.
3. `issue.md` e `assets/`: telas e mensagens esperadas.
4. ADRs da issue em `adr/`.

## 2. Analisar cada repositório

Para cada repositório que a issue toca, descubra lendo o projeto (não pergunte o que dá para descobrir):

| O quê | Onde procurar |
| --- | --- |
| Framework de teste | `pom.xml` / `build.gradle` (JUnit, Mockito, AssertJ), `package.json` (Jest, Vitest, Testing Library) |
| Onde ficam os testes e como se chamam | `src/test/java/...`, `*Test.java`, `__tests__/`, `*.test.ts(x)`, `*.spec.ts(x)` |
| **Já existe teste de integração?** | **back:** `@SpringBootTest`, `@WebMvcTest`, `@DataJpaTest`, `MockMvc`, `WebTestClient`, Testcontainers, `*IT.java`, `src/integrationTest/`, perfil de teste com banco. **front:** testes de componente com Testing Library que renderizam página ou fluxo, MSW ou mock de API, Cypress ou Playwright |
| Como rodar | scripts do `package.json`, `mvn test`, `./gradlew test`, README, CI (`.gitlab-ci.yml`) |
| **Dependências para rodar** | o que precisa estar de pé para os testes e para a aplicação: banco, fila, cache, outros serviços. Procure `docker-compose.yml`/`compose.yaml`, Testcontainers, perfis de teste (`application-test.yml`), seeds e scripts do README. Anote o comando que sobe, o que derruba e se depende de um arquivo protegido (como `.env`): o guard deixa o programa usar o arquivo com `--env-file`, mas o agente nunca lê o conteúdo |
| Regras do projeto para testes | skills do projeto (`.claude/skills/`, `.agents/skills/` do repositório e da pasta raiz, e as de `~/.claude/skills/` que citam o projeto), `CLAUDE.md`, `AGENTS.md`, regras de cobertura do Sonar, padrões de nome |

**Regra dos testes de integração (decidida pelo dev):**

- **O repositório já tem testes de integração** → planeje testes de integração onde o critério pede: contrato da API (status, campos, erros), persistência e consultas, permissões, fluxo entre camadas. Siga o mesmo estilo dos testes de integração que já existem.
- **O repositório não tem testes de integração** → **não** planeje testes de integração e não proponha criar a estrutura para eles. Cubra o critério com teste unitário na camada mais próxima (exemplo: controller com o serviço mockado, para status e formato da resposta). Registre em **Limites da cobertura** o que só um teste de integração provaria de verdade.
- A decisão é **por repositório**: o back pode ter integração e o front não, e vice-versa.
- Se um repositório não tiver **nenhum** teste, diga isso ao dev antes de continuar.

Registre o que encontrou na seção **Ambiente de testes**, citando os arquivos que comprovam (exemplo: "`ProdutoControllerIT.java` usa `@SpringBootTest` + Testcontainers"). Inclua os comandos para subir e derrubar as dependências: o quinta-feira usa esses comandos para rodar os testes, e o sábado, para o roteiro do teste manual. Nunca aponte para banco ou serviço de produção. Se não der para descobrir como subir algo, pergunte ao dev.

## 3. Que testes entram (e quais não entram)

Todo teste prova **um comportamento que um critério de aceite pede**, com um cenário real: **entra X, sai Z**. O teste existe porque o critério existe.

**Nunca entram testes genéricos**, que não provam nenhum critério:
- tipo ou formato de retorno sem regra de negócio ("o método retorna uma String", "a lista não é nula");
- estrutura do código ("a classe tem menos de X linhas", "o método é público", "a classe tem a anotação Y");
- getters, setters, construtores e mapeamentos triviais;
- comportamento do próprio framework ou de bibliotecas ("o Spring injeta o bean", "o React renderiza");
- teste só para subir a cobertura.

Se um teste não aponta para um critério F ou T, ele sai do plano.

**Para cada critério, pense nas cinco categorias:**

| Categoria | O que prova | Exemplo |
| --- | --- | --- |
| **Happy path** | o fluxo principal com dados válidos e típicos | categoria `eletronicos` com 3 produtos → lista com os 3 |
| **Edge case** | entradas incomuns, mas válidas | categoria sem nenhum produto → lista vazia e mensagem "Nenhum produto encontrado"; nome com acento ou maiúsculas |
| **Cenário de borda** | valores exatamente no limite e logo antes ou depois | página com exatamente 20 itens (o limite), com 21 → a segunda página tem 1 item |
| **Tratamento de erro** | entrada inválida, falha de dependência, permissão | categoria inexistente → 400 `categoria_invalida` e o front mostra "Categoria inválida"; banco fora → 503; sem login → 401 |
| **Mocks** | (não é um tipo de teste) o que precisa ser simulado em cada teste e o que deve devolver | repositório mockado devolvendo 3 produtos; API mockada no front devolvendo 400 |

- Todo critério tem pelo menos o **happy path**.
- Tratamento de erro, edge case e borda entram sempre que o critério, a regra de negócio ou o contrato permitirem. Se uma categoria não se aplica a um critério, diga em uma linha por quê, na tabela de cobertura. Não invente cenário só para preencher.
- Os exemplos listados embaixo de cada critério no spec e no tech-plan são o ponto de partida: cada um vira um teste ou uma linha de teste parametrizado. O caso difícil apontado ali é obrigatório.
- Limites que aparecem em regras de negócio (tamanho máximo, quantidade, data, valor) sempre ganham teste de borda: no limite, um abaixo e um acima.

**Testes de regressão.** Quando a issue nasce de um bug (a issue diz que é bug, ou o ponto de partida é o `contexto.md` de uma triagem do sábado), cada bug relatado ganha um teste marcado `[regressão]`: ele reproduz o bug com os dados do relato (inventados, nunca reais), falha no código de hoje e prova a regra violada. Nível: o mais baixo que pega o bug (unitário para regra e cálculo; integração para contrato, consulta, transação, e só onde o repositório já tem integração). O nome do teste é a regra de negócio, não o número do bug. Esse teste não conta como "teste para subir cobertura": ele existe porque algo quebrou de verdade.

**Histórico do projeto.** Se a pasta raiz tiver `.semana/licoes.md` ou `.semana/regras-aprendidas.md`, veja quais bugs e regras tocam as áreas desta issue. Área com bug repetido ganha atenção extra nos testes de erro, de borda e de edge case.

## 4. Montar os testes

- **Todo critério F e T tem pelo menos um teste.** Critério sem teste é erro. Critério que você não consegue transformar em teste volta para quem escreveu (F → Segunda-feira, T → Terça-feira): aponte ao dev, não reescreva o critério.
- Cada exemplo listado embaixo de um critério (inclusive o caso difícil) vira um caso de teste ou uma linha de um teste parametrizado.
- Erros do contrato precisam de teste nos dois lados: o back devolve, o front mostra.
- **Tipos:** `unitário`, `integração` (só se o repositório já tem), `componente` (front).
- **Repositório:** `[back]` ou `[front]`, como nos critérios T.
- **Alvo:** a camada ou o componente que o teste exercita, como está no `## Shape` do tech-plan (exemplo: "serviço de produtos", "página de listagem"). Nome exato de classe, método e arquivo de teste é do implementador, seguindo o padrão do repositório.
- **Categoria:** happy path, edge case, borda ou erro.
- **Entrada:** os dados concretos que entram (valores reais, não "uma categoria válida").
- **Saída esperada:** o resultado concreto e verificável (status, campos e valores, texto exato da mensagem, quantidade de itens, o que foi ou não gravado). Nunca "funciona corretamente" ou "retorna o esperado".
- **Cenário:** Dado / Quando / Então, usando a entrada e a saída acima.
- **Mocks:** cada dependência simulada e o que ela devolve nesse teste (exemplo: "repositório de produtos devolve lista vazia"; "API devolve 400 `categoria_invalida`"). Diga também o que é real. Siga o estilo de mock que o repositório já usa. O que o mock devolve tem de existir na dependência real (contrato, documentação, resposta gravada): mock que devolve algo impossível faz o teste passar contra um comportamento que não existe.
- **De onde vem o esperado:** a saída esperada vem da spec, de um exemplo resolvido ou de um valor conhecido, nunca de uma conta feita do mesmo jeito que o código faria. Teste que recalcula o esperado como o código passa sempre e não prova nada.
- **Pela interface:** o teste exercita a camada pela interface dela (o endpoint, o método público do serviço, o componente), não por métodos privados nem conferindo chamadas internas.
- Numere os testes **TC-01, TC-02...**
- Agrupe pelas fatias do spec/tech-plan (S1, S2...), na ordem das fatias. Essa é a ordem em que o implementador escreve os testes.
- Não planeje teste de layout visual, de biblioteca de terceiros ou de código que a issue não toca.
- Respeite as regras de qualidade do projeto (Sonar e outras) também nos testes: sem duplicação desnecessária (prefira teste parametrizado), sem teste gigante.

## Pacotes de implementação

O implementador (quinta-feira) trabalha **um pacote por vez**: escreve os testes do pacote, confirma que falham, implementa, passa pela revisão e faz um commit. Feche o plano com a seção `## Pacotes`:

- **Um pacote = uma fatia em um repositório** (exemplo: `P1 = S1 [back]`, `P2 = S1 [front]`). Numere P1, P2... na ordem em que devem ser feitos.
- Todo teste (TC) está em **exatamente um** pacote, e todo pacote tem pelo menos um teste.
- **Ordem:** o back de uma fatia vem antes do front da mesma fatia quando o front depende do contrato. Fatias seguem a ordem do spec e do tech-plan. Diga em "Depende de" o que precisa estar pronto antes.
- Pacote grande demais para uma revisão confortável (muitos testes ou muitas camadas): divida em P1a, P1b, cada um com seus testes, sem quebrar um critério no meio.
- Issue de um repositório só: os pacotes são as fatias.

**Trilhas em paralelo (back e front ao mesmo tempo).** Quando a issue mexe no back e no front, em **repositórios separados**, e o tech-plan tem o contrato (`## Surface`) completo, organize os pacotes em duas trilhas que andam ao mesmo tempo:
- **Trilha back** (`B1`, `B2`...) e **trilha front** (`F1`, `F2`...). Dentro de cada trilha, a ordem segue as fatias. Uma trilha não depende da outra.
- Os pacotes do front são implementados com **dados simulados** no lugar da API (veja "Dados simulados" na skill `implementar`). Os testes do front simulam a API dentro dos próprios testes, no estilo que o repositório já usa, com respostas que seguem o contrato.
- **Pacote de integração** (`PI`), sempre o último, depende de todos os pacotes das duas trilhas: tira os dados simulados, liga o front ao back real e ajusta o que divergiu. Os testes de integração (o front falando com o back de verdade, rodando local, onde o repositório já tem esse tipo de teste) e uma verificação de que não sobrou nenhum dado simulado ficam nele.
- Sem as duas condições (repositórios separados e contrato completo), ou em issue de uma camada só, não há trilhas: os pacotes seguem em sequência, como antes.

## 5. Modelo do test-plan.md

```markdown
# Plano de testes — #<iid> <título>

**Status:** Rascunho | Em revisão | Aprovado
**Aprovado em:** <AAAA-MM-DD — dev: "<as palavras dele>">
**Fontes:** spec.md (F1–Fn), tech/tech-plan.md (T1–Tn)

## Ambiente de testes

| Repositório | Framework | Onde ficam os testes | Integração? | Evidência | Como rodar |
| --- | --- | --- | --- | --- | --- |
| back | JUnit 5 + Mockito | `src/test/java` | sim | `ProdutoControllerIT.java` (`@SpringBootTest`) | `./mvnw test` |
| front | Vitest + Testing Library | `src/**/__tests__` | não | nenhum teste de página ou fluxo encontrado | `npm test` |

**Dependências:** banco PostgreSQL via `docker compose --env-file .env up -d db` (derrubar: `docker compose down`). Integração do back usa Testcontainers (sobe sozinho, precisa do Docker rodando). Front não precisa de nada.

## Cobertura dos critérios

| Critério | Happy path | Edge case | Borda | Erro |
| --- | --- | --- | --- | --- |
| F1 | TC-01 | TC-03 | TC-04 | TC-05 |
| T1 [back] | TC-02 | — (sem entrada variável) | — | TC-06 |

## Testes

### S1: <fatia>

#### TC-01 — categoria com produtos lista só esses produtos · cobre F1
- **Categoria:** happy path · **Tipo:** unitário · **Repositório:** [back] · **Alvo:** serviço de produtos
- **Entrada:** `categoria = "eletronicos"`; existem 3 produtos em `eletronicos` e 2 em `livros`
- **Saída esperada:** lista com exatamente os 3 produtos de `eletronicos`, `total = 3`
- **Dado** 3 produtos em `eletronicos` e 2 em `livros`
- **Quando** listar com `categoria = "eletronicos"`
- **Então** recebe os 3 de `eletronicos` e nenhum de `livros`
- **Mocks:** repositório de produtos devolve os 3 produtos de `eletronicos`; o resto é real

#### TC-05 — categoria inexistente é recusada · cobre F1
- **Categoria:** erro · **Tipo:** integração · **Repositório:** [back] · **Alvo:** endpoint de listagem
- **Entrada:** `GET /produtos?categoria=xyz`
- **Saída esperada:** status `400`, corpo `{"erro": "categoria_invalida"}`
- ...

## Pacotes

| Pacote | Escopo | Repositório | Testes | Depende de |
| --- | --- | --- | --- | --- |
| P1 | S1 [back] | meu-projeto-backend | TC-01..TC-06 | — |
| P2 | S1 [front] | meu-projeto-frontend | TC-07..TC-10 | P1 (contrato) |

Com trilhas em paralelo:

| Pacote | Trilha | Escopo | Repositório | Testes | Depende de |
| --- | --- | --- | --- | --- | --- |
| B1 | back | S1 [back] | meu-projeto-backend | TC-01..TC-06 | — |
| F1 | front | S1 [front], dados simulados | meu-projeto-frontend | TC-07..TC-10 | contrato aprovado |
| PI | integração | S1 [back] + [front] | os dois | TC-11..TC-12 | B1, F1 |

## Dados de teste

<massas, fixtures e usuários necessários; o que reaproveitar do que o projeto já tem>

## Limites da cobertura

| O que não fica provado | Por quê | Risco |
| --- | --- | --- |
| consulta real no banco do filtro | back sem testes de integração | médio |

## Fora dos testes

- Layout visual: segue as imagens de `assets/`, conferido na revisão.

## Dúvidas em aberto

Nenhuma.

## Histórico

- <AAAA-MM-DD> — criado
```

## 6. Antes de pedir aprovação

- A tabela **Cobertura dos critérios** tem uma linha para **cada** critério F e T, nenhum sem happy path, e cada categoria vazia tem o motivo.
- Todo teste aponta para um critério. Nenhum teste genérico (tipo de retorno, estrutura, getter, framework).
- Todo teste tem entrada e saída esperada concretas, e os mocks com o que devolvem.
- A seção `## Pacotes` existe, cobre todos os testes uma vez só e está na ordem certa.
- O ambiente de cada repositório está preenchido com evidência.
- Nenhum teste de integração num repositório que não tem integração.

Mostre o plano ao dev e pare. Quando ele aprovar, escreva em **Aprovado em** a data e as palavras dele. Nunca escreva uma aprovação que ele não deu.
