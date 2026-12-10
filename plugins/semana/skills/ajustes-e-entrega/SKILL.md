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
**Como subir:** <comandos do README/projeto para rodar back e front, dados ou usuário de teste necessários>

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

1. Confirme que a revisão final está aprovada e a árvore está limpa em cada repositório.
2. Envie a branch: `git push -u origin <pasta-da-issue>`. Nunca `--force`.
3. **Mensagem do MR:** procure uma skill do projeto para mensagem de MR e siga. Se não houver, use um template do repositório (`.gitlab/merge_request_templates/`). Se não houver nenhum, escreva com: link da issue, resumo do que muda, o que foi feito por pacote, como foi testado (testes automatizados, nota da revisão final, teste manual do dev), decisões (ADRs) e o que o revisor deve olhar.
4. Abra com `glab mr create --source-branch <pasta-da-issue> --target-branch <branch principal> --title "<título>" --description "<mensagem>"`, rodando de dentro de cada repositório.
5. Issue com back e front: **um MR em cada repositório**, cada um com o link do outro na descrição.
6. Mande ao dev os links dos MRs e registre-os em `impl/pacotes.md`.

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

### Pequeno → pacote de ajuste
1. Escreva `docs/<pasta>/impl/ajustes/AJ-NN.md` (próximo número livre):

```markdown
# AJ-01 — <título curto>

**Origem:** teste manual do dev | comentário no MR <link> | pedido do dev
**Tipo:** bug (o código não faz o que a spec diz) | ajuste de detalhe
**Repositório:** [back] meu-projeto-backend
**Critério relacionado:** F2 (não muda o critério)

## O que acontece hoje
<passos> → <o que acontece>

## O que deve acontecer
**Entrada:** <dados concretos> → **Saída esperada:** <resultado concreto>

## Testes
- **TC-AJ01-1** — <cenário> · entrada → saída esperada · mocks
<inclua o caso de erro ou de borda se o ajuste tiver>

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

## 4. Dúvidas

Responda com base no que existe: pasta da issue, `contexto.md`, commits, código. Cite arquivo e linha. Se a resposta depende de algo que você não confirmou, diga que não sabe e o que precisaria olhar.
