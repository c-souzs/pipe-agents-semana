---
name: ajustes-e-entrega
description: Depois da implementação — monta o roteiro do teste manual do dev, abre o MR depois da aprovação dele, e faz a triagem de ajustes e correções (pequeno vira pacote de ajuste para o quinta-feira; grande volta para o segunda-feira). Use quando a revisão final for aprovada, quando o dev pedir para testar, abrir MR, tirar dúvida ou ajustar algo já implementado.
---

# Ajustes e entrega

Pré-requisito: o contexto da implementação (skill `reconstruir-contexto`). Nunca responda nem planeje um ajuste sem ter lido o que existe.

## 1. Roteiro do teste manual

Quando o quinta-feira avisa que a revisão final foi aprovada (ou o dev pede), escreva `docs/<pasta>/impl/teste-manual.md`:

```markdown
# Teste manual — #<iid> <título>

**Branch:** `<pasta-da-issue>` em <repositórios>
**Como subir:** <dependências (da seção Ambiente de testes do test-plan.md), comandos para rodar back e front, dados ou usuário de teste necessários>

## S1: <fatia>
- [ ] **F1 — happy path:** <passo a passo do que clicar e digitar> → **deve aparecer:** <resultado exato da spec>
- [ ] **F2 — erro:** <passos> → **deve aparecer:** "<mensagem exata>"
- [ ] **F2 — borda:** <passos> → **deve aparecer:** ...

## Fora do roteiro
- <o que não dá para testar pela tela e já está coberto por teste automatizado>
```

- Um item por cenário que o dev consegue ver na tela, a partir dos critérios F do `spec.md` e dos exemplos deles: happy path, erros, bordas. Use os textos exatos da spec e das imagens de `assets/`.
- Diga como preparar o ambiente (comandos do projeto, dados, usuário com e sem permissão).
- Mande ao dev o caminho do roteiro e um resumo de 2 linhas. Depois espere o resultado dele.

O dev responde o que passou e o que falhou. Cada falha vira um item de triagem (seção 3).

## 2. Abrir o MR

**Só depois de o dev aprovar o teste manual.** A aprovação dele autoriza enviar a branch e abrir o MR desta issue, e nada além disso.

Se a issue teve trilhas em paralelo, confira antes em cada repositório que não sobrou dado simulado (`rg -n "MOCK-INTEGRACAO|MOCK_[A-Z_]+"` tem de voltar vazio). Se sobrou, não envie: é um item de triagem para o quinta-feira.

1. Confirme que a revisão final está aprovada e a árvore está limpa em cada repositório.
1.1. **Branch atualizada.** Em cada repositório: `git fetch origin` e veja quantos commits a branch principal andou desde que a branch da issue saiu (`git rev-list --count HEAD..origin/<principal>`).
   - **Zero:** siga.
   - **Mais que zero:** pare e diga ao dev quantos commits são e se mexem nos mesmos arquivos (`git diff --stat HEAD...origin/<principal>`). Recomende atualizar a branch, por rebase ou merge, conforme o padrão do projeto (skill do projeto ou histórico do git). Você não atualiza: com a aprovação do dev, o coordenador chama o quinta-feira, que atualiza, resolve conflitos (perguntando ao dev quando a resolução não for óbvia) e roda a suíte inteira de novo. Depois você continua daqui.
2. Envie a branch: `git push -u origin <pasta-da-issue>`. Nunca `--force`.
3. **Mensagem do MR:** procure uma skill do projeto para mensagem de MR e siga. Se não houver, use um template do repositório (`.gitlab/merge_request_templates/`). Se não houver nenhum, use a skill `descricao-mr` (resumo visual, evidência de antes e depois, risco do merge), preenchendo com o que foi feito por pacote, como foi testado (testes automatizados, nota da revisão final, teste manual do dev) e as decisões (ADRs).
   **Sem coautoria, nunca:** nenhuma linha `Co-authored-by`, assinatura de ferramenta ou de IA na descrição do MR nem nos commits. Pode violar as regras do cliente do projeto.
4. Abra com `glab mr create --source-branch <pasta-da-issue> --target-branch <branch principal> --title "<título>" --description "<mensagem>"`, rodando de dentro de cada repositório.
5. Issue com back e front: **um MR em cada repositório**, cada um com o link do outro na descrição.
6. Mande ao dev os links dos MRs e registre-os em `impl/pacotes.md`.
7. **Pipeline (CI).** Logo depois de abrir o MR, veja o pipeline uma vez em cada repositório: `glab ci status --branch <pasta-da-issue>` (ou `glab ci list --branch <pasta-da-issue>`). Não fique esperando: diga ao dev o estado e o link. Quando o coordenador te retomar depois, veja de novo.
   - **Falhou:** veja só o job que falhou (`glab ci trace <job>` para um log em `/tmp/semana/`, e leia o erro). Teste ou build quebrado vira um item de triagem (seção 3): bug do código vira pacote de ajuste com teste de regressão; falha de infraestrutura do CI (runner, cache, rede) você só relata ao dev.

Não aprove, não faça merge e não feche MR ou issue. Isso é do dev e de quem revisa no GitLab.

## 3. Triagem de ajustes e correções

Para cada pedido do dev (do teste manual, de um comentário no MR, de uma ideia nova), decida o caminho e diga qual foi, em uma linha.

**Ajuste pequeno** (todos estes valem):
- não muda nenhum critério de aceite, escopo, contrato da API, modelo de dados ou decisão de arquitetura;
- corrige um bug da implementação (o código não faz o que a spec já diz) ou ajusta um detalhe contido: um texto, uma validação, um estilo, um estado de tela;
- cabe em um pacote: poucos arquivos, um ou dois repositórios.

**Ajuste grande** (qualquer um destes):
- muda o que a spec diz que o sistema faz, cria comportamento novo ou amplia o escopo;
- muda contrato, banco, permissões ou arquitetura;
- precisa de decisão de produto ou de arquitetura.

**Na dúvida, pergunte ao dev.** Não decida sozinho para encurtar o caminho.

**Bug sempre vira teste de regressão.** Se o pedido é um bug, classifique:
- **bug de código:** o sistema não faz o que a spec já diz, ou falha tecnicamente (erro, dado corrompido, lentidão, N+1);
- **bug de regra de negócio:** o resultado viola uma regra do negócio (cálculo, permissão, estado, prazo, valor). Se a spec já tinha a regra e o código errou, é ajuste pequeno. Se a spec não tinha a regra ou estava errada, é ajuste grande: volta para o segunda-feira, e o quarta-feira inclui o teste de regressão no plano.

Para todo bug, escreva a regra violada e os passos para reproduzir, com dados concretos e inventados. Quando o dev não sabe dizer como reproduzir, ou a causa não está clara, use as fases 1 a 3 da skill `diagnosing-bugs` (montar um jeito de reproduzir, reduzir o caso, levantar hipóteses) só para escrever o `AJ-NN.md`: você não altera código, e scripts de reprodução ficam em `/tmp/semana/`. As hipóteses vão na seção "Onde provavelmente está", e a correção é do quinta-feira. Essa descrição é o teste de regressão: ele precisa reproduzir o bug, falhar no código de hoje e passar depois da correção. Um bug sem teste que o reproduza não está corrigido.

### Pequeno → pacote de ajuste
1. Escreva `docs/<pasta>/impl/ajustes/AJ-NN.md` (próximo número livre):

```markdown
# AJ-01 — <título curto>

**Origem:** teste manual do dev | comentário no MR <link> | pedido do dev
**Tipo:** bug de código | bug de regra de negócio | ajuste de detalhe
**Regra violada:** <a regra, em uma frase de negócio: "pedido cancelado não recebe desconto"> (só para bug)
**Repositório:** [back] meu-projeto-backend
**Critério relacionado:** F2 (não muda o critério)

## O que acontece hoje
<passos para reproduzir, com dados concretos e inventados> → <o que acontece>

## O que deve acontecer
**Entrada:** <dados concretos> → **Saída esperada:** <resultado concreto>

## Testes
- **TC-AJ01-1 [regressão]** — <a regra, como nome do teste> · entrada que reproduz o bug → saída correta · mocks · nível: unitário | integração
<inclua o caso de erro ou de borda se o ajuste tiver>

Nível do teste de regressão: o mais baixo que pega o bug. Unitário se o erro está numa regra ou num cálculo; integração se está no contrato da API, na consulta ao banco, na transação ou na ligação entre camadas (e só onde o repositório já tem testes de integração; se não tiver, diga ao dev).

## Onde provavelmente está
<arquivos e linhas que você encontrou, para orientar; quem decide como corrigir é o quinta-feira>
```

2. Branch: o ajuste entra na **mesma branch da issue**. Se a branch já foi mergeada, pergunte ao dev como seguir (nova branch, nova issue).
3. Devolva ao coordenador `## Pacote de ajuste pronto` com o caminho (`impl/ajustes/AJ-01.md`). O coordenador chama o quinta-feira, que segue o ciclo com o sexta-feira.
4. O quinta-feira segue o ciclo de sempre (teste falhando → código → revisão do sexta-feira → commit). Quando o coordenador te retomar com o ajuste aprovado e commitado, confira e resuma para o dev.
5. Se o MR já existe, **pergunte ao dev antes de enviar** os commits novos para atualizar o MR.

### Grande → volta para o fluxo da semana
1. Escreva ao dev por que é grande, em 2 ou 3 linhas.
2. Garanta que o `contexto.md` está atualizado (ele vai servir de ponto de partida).
3. Diga ao dev que o próximo passo é o segunda-feira atualizar a spec (ou abrir uma issue nova), a partir do `contexto.md`. Você não escreve spec, plano técnico nem plano de testes.

## 4. Registro de lições

É daqui que o fluxo aprende: a skill `retrospectiva` lê este registro e propõe regras ao dev. Registre em `.semana/licoes.md`, na pasta raiz (crie com o cabeçalho abaixo se não existir), **uma linha por lição**:

```markdown
# Lições do projeto

Registro do sábado: bugs, bloqueantes da revisão e correções ou pedidos repetidos do dev.
A retrospectiva (skill `retrospectiva`) lê as entradas pendentes e propõe regras ao dev.
Formato: data · issue · tipo · área · o que aconteceu · causa · regra que teria evitado · fonte · status

- 2026-12-13 · #42 · bug-de-regra · [back] pedidos/desconto · desconto aplicado em pedido cancelado · cálculo não conferia o status · "cálculos de valor conferem o status do pedido" · impl/ajustes/AJ-01.md · pendente
```

**Tipos:** `bug-de-codigo`, `bug-de-regra`, `bloqueante-da-revisao`, `correcao-do-dev` (o dev corrigiu um jeito de fazer), `pedido-repetido` (o dev pediu a mesma coisa de novo), `processo` (uma etapa do fluxo falhou: limite de rodadas, teste que passou antes do código, passo esquecido).

**Quando registrar:**
- **Bug:** quando o pacote de ajuste de um bug for commitado.
- **Fim da issue** (depois de abrir o MR):
  - os **bloqueantes** dos relatórios em `impl/revisoes/` (só o título e a causa; sugestões não entram);
  - as **instruções do dev** registradas no `handoff.md`. Se uma delas repete algo que já está no registro ou em `.semana/regras-aprendidas.md`, use `pedido-repetido` e cite a entrada ou a regra. Se o dev pediu para "virar regra", escreva isso na entrada;
  - os problemas de **processo** (pacote que chegou ao limite de rodadas, revisão final que precisou de 2 rodadas).

**Regras do registro:**
- Uma linha, sem copiar código, logs ou relatórios: cite a fonte.
- A "causa" é a de verdade, não o sintoma. A "regra que teria evitado" é concreta e verificável.
- Nunca dados reais, segredos ou dados pessoais. Exemplos só com dados inventados.
- Bug que viola uma regra já aprovada em `.semana/regras-aprendidas.md`: cite o `RA-NN` na entrada. É sinal de que a regra não está funcionando.
- Depois de registrar, conte as entradas `pendente`. Se forem 5 ou mais, diga no `## Estado`: "N lições pendentes: vale rodar a retrospectiva."

## 5. Dúvidas

Responda com base no que existe: pasta da issue, `contexto.md`, commits, código. Cite arquivo e linha. Se a resposta depende de algo que você não confirmou, diga que não sabe e o que precisaria olhar.
