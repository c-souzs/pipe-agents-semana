---
name: plano-de-issues
description: Método e modelo do plano de várias issues — dependências explícitas e inferidas, ondas de implementação, caminho crítico, trilhas por dev e sugestões de divisão, em docs/planejamento/. Use quando o domingo montar ou atualizar um plano de issues.
---

# Plano de issues

## Entradas

O coordenador te passa:
- a pasta do plano: `docs/planejamento/<AAAA-MM-DD>-<nome>/`;
- os resumos das issues em `/tmp/explorador/planejamento/<nome>/NNN.md` (um por issue, feitos pelo explorador);
- os devs disponíveis e o foco de cada um (back, front ou os dois), se o dev informou;
- o plano anterior, se for um replanejamento.

**Primeiro passo:** copie os resumos para `docs/planejamento/<...>/issues/` (o plano tem de ser lido depois, e `/tmp` some). Se um resumo estiver incompleto para decidir uma dependência, peça ao coordenador que o explorador leia de novo aquela issue, dizendo o que falta.

**Identificador da issue:** com um projeto só no GitLab, use `#NNN`. Com mais de um (back e front em projetos separados), use `projeto#NNN` em todo o plano, porque os números se repetem entre projetos.

## 1. Dependências

Para cada par de issues, a pergunta é: **uma precisa de algo que a outra entrega?**

**Explícitas** (estão escritas): "depende de #4", "bloqueada por", issues ligadas no GitLab, checklist que cita outra issue, ordem dentro de um épico ou milestone quando a issue diz que é sequencial.

**Inferidas** (você deduz, e o dev confirma). Os sinais mais fortes:
1. **Contrato:** a issue A cria ou muda um endpoint, evento, fila ou campo de resposta que a issue B consome.
2. **Dados:** A cria a tabela, a entidade ou a coluna que B lê ou grava.
3. **Componente compartilhado:** A cria o componente, serviço ou utilitário que B usa.
4. **Permissão ou perfil:** A cria o perfil ou a regra de acesso que B exige.
5. **Tela base:** A cria a página ou o fluxo onde B acrescenta algo.

Mesmo módulo sem uma entregar algo à outra **não** é dependência: é **risco de conflito** (vai para a divisão por dev, não para a ordem).

Cada dependência registra: quem depende de quem, o tipo (explícita ou inferida), o motivo em uma linha e o status (`confirmada`, `a confirmar`, `descartada`). Só as explícitas e as confirmadas entram nas ondas; as `a confirmar` aparecem marcadas no diagrama e vão para as perguntas.

**Ciclo** (A depende de B, e B de A): não escolha um lado. Mostre o ciclo ao dev e proponha como quebrar, quase sempre dividindo uma das issues (por exemplo, "A1: criar o contrato" antes de B, "A2: tela que usa o resultado de B" depois).

## 2. Tamanho

Estime cada issue como **P**, **M** ou **G** a partir do resumo (quantas fatias, front e back, banco, integração externa). É uma estimativa grosseira para balancear o trabalho: diga que o dev pode corrigir. Use pesos P=1, M=2, G=3.

## 3. Ondas

Ordene em ondas (ordenação topológica):
- **Onda 0:** issues sem dependência pendente. Destaque as **issues base**: as que mais issues usam (contrato, modelo de dados, componente compartilhado). Elas destravam o resto.
- **Onda N:** issues cujas dependências estão todas em ondas anteriores.
- Dentro de uma onda, as issues base e as do caminho crítico vêm primeiro.

## 4. Caminho crítico

A cadeia de dependências com a maior soma de pesos. Ela define o prazo mínimo: atraso nela atrasa tudo. Diga quais issues estão nele.

## 5. Divisão por dev

Monte **trilhas**, uma por dev, onda por onda:
1. Respeite o foco de cada dev (back, front).
2. Deixe uma cadeia (A → B) com o mesmo dev quando isso evita uma passagem de contexto, desde que não atrase outra trilha.
3. **Não coloque em paralelo** issues com risco de conflito (mesmos arquivos, módulo ou tabela), mesmo sem dependência entre elas. Se não der para evitar, diga e recomende quem faz primeiro.
4. Equilibre a soma de pesos entre as trilhas em cada onda.
5. Issue que espera outra de outra trilha: anote "espera <issue> de <dev>".

Se o dev não informou quantas pessoas são, monte as ondas e o caminho crítico e pergunte antes de dividir.

## 6. Sugestões

- **Dividir uma issue** quando uma parte dela é base para outras e o resto não (por exemplo, separar o contrato da tela).
- **Antecipar** uma issue pequena que destrava muitas.
- **Riscos:** issues vagas demais para estimar, áreas com histórico de bug (`.semana/licoes.md`), dependências de fora (outra equipe, sistema externo).

## 7. Modelo do plano

Grave em `docs/planejamento/<AAAA-MM-DD>-<nome>/plano.md`:

````markdown
# Plano — <nome>

**Issues:** <lista> · **Devs:** <nomes ou "dev 1, dev 2", com foco> · **Criado em:** <data>
**Aprovado em:** <data e palavras do dev, só depois da aprovação>

## Issues

| Issue | Título | Tamanho | Repositórios | Onda | Dev |
| --- | --- | --- | --- | --- | --- |
| #4 | Cadastro de categorias | M | back | 0 | dev 1 |

Resumos completos em `issues/`.

## Dependências

| Issue | Depende de | Tipo | Motivo | Status |
| --- | --- | --- | --- | --- |
| #3 | #4 | inferida | #3 lista produtos por categoria; a entidade Categoria nasce na #4 | a confirmar |

```mermaid
graph LR
  I4["#4 Cadastro de categorias"] --> I3["#3 Filtro por categoria"]
  I7["#7 ..."] -.->|a confirmar| I9["#9 ..."]
```

## Ondas

- **Onda 0 (base):** #4, #10
- **Onda 1:** #3, #7
- ...

## Caminho crítico

#4 → #3 → #12 (peso 7). Atraso aqui atrasa a entrega.

## Divisão por dev

| Dev | Onda 0 | Onda 1 | Onda 2 |
| --- | --- | --- | --- |
| dev 1 (back) | #4 | #3 | #12 (espera #7 de dev 2) |

**Risco de conflito:** #7 e #9 mexem em `PedidoService`: não em paralelo; #7 primeiro.

## Sugestões

- <dividir, antecipar, riscos>

## Perguntas em aberto

1. <pergunta, opções e recomendação>

## Mudanças no GitLab

<só o que o dev aprovou e foi feito: vínculos criados, responsáveis atribuídos; ou "nenhuma">

## Histórico

- <data>: <criado | atualizado: o que mudou e por quê>
````

## 8. Replanejamento

Com plano anterior: mantenha as dependências já confirmadas ou descartadas pelo dev e as decisões dele. Acrescente as issues novas, refaça ondas, caminho crítico e divisão, e registre no **Histórico** o que mudou. Issues já concluídas (fechadas ou com MR mergeado, segundo o resumo) saem das ondas e aparecem como "concluída".

## 9. Mudanças no GitLab (só com aprovação)

Nada muda no GitLab por padrão. Se o dev aprovar, nas palavras dele, uma ação específica, faça só ela e registre no plano:
- **Vincular issues:** `glab api --method POST "projects/:id/issues/<iid>/links" -f target_project_id=<id> -f target_issue_iid=<iid> -f link_type=<relates_to|blocks>`. O tipo `blocks` só existe em alguns planos do GitLab: se der erro, use `relates_to` e avise.
- **Atribuir:** `glab issue update <iid> --assignee <usuário>`.

Nunca comente nem mude título, descrição ou rótulos das issues.

## 10. Antes de pedir aprovação

- Toda issue está numa onda (ou marcada como concluída ou bloqueada por pergunta).
- Toda dependência inferida tem motivo e status.
- Nenhum ciclo ficou escondido.
- A divisão respeita o foco de cada dev e os riscos de conflito.

Mostre ao coordenador, em `## Para o dev`: o caminho do plano, as ondas em uma linha cada, o caminho crítico, as dependências a confirmar e as perguntas. Quando o dev aprovar, escreva em **Aprovado em** a data e as palavras dele.
