---
name: spec-funcional
description: Escreve a spec funcional (spec.md) de uma issue — problema, escopo, regras de negócio e critérios de aceite funcionais em EARS — sem decidir nada técnico. Use depois da issue-gitlab, sempre que for especificar uma atividade.
---

# Spec funcional

A spec diz **o que** o sistema deve fazer e como verificar isso. Ela não diz **como** construir: arquitetura, contratos de API, modelo de dados, bibliotecas e desempenho são do Terça-feira, no `tech/tech-plan.md`.

O `spec.md` fica na pasta da issue: `docs/<NNN>-<palavras>/spec.md`.

## Antes de perguntar

1. Leia o `issue.md` e as imagens de `assets/` por completo.
2. Leia o código e os docs que ajudam a entender o comportamento atual. Fatos você descobre lendo, decisões você pergunta.
3. Leia os ADRs de `docs/*/adr/` que tenham relação com a atividade e o `.specs/STATE.md` da issue, se existir. Siga as decisões que ainda valem, ou pergunte ao dev se for preciso contrariar alguma.

## Como perguntar

- Pergunte só o que é decisão do dev e afeta o comportamento: escopo, regra de negócio, prioridade, o que o usuário vê, como tratar um erro.
- Rodadas de 3 a 5 perguntas, as mais importantes primeiro, com opções e a sua recomendação.
- **Só a fronteira:** numa rodada entram só as perguntas que não dependem da resposta de outra ainda aberta. A que depende vai para a rodada seguinte. A cada resposta, refaça a lista: o que ficou decidido libera novas perguntas.
- Escreva cada pergunta de modo que "sim" aceite a sua recomendação.
- **Fato não é pergunta:** o que dá para descobrir lendo código, docs ou histórico, você descobre (ou pede ao `explorador`). Ao dev vão só as decisões. A rodada termina quando não sobra nenhuma decisão em aberto nem nada assumido em silêncio.
- Nunca troque uma pergunta por uma suposição. Decisões secundárias (texto exato de uma mensagem dentro do padrão, ordem de campos sem regra) você decide e lista em **Suposições**.
- Se aparecer uma pergunta técnica ("guardar em cache?", "qual tabela?"), não decida: anote em **Para o planejamento técnico**.

## Critérios de aceite

Escreva em EARS, com um resultado observável e um valor concreto em cada critério:

| Padrão | Modelo |
| --- | --- |
| Sempre | O sistema DEVE <resposta> |
| Evento | QUANDO <gatilho> ENTÃO o sistema DEVE <resposta> |
| Estado | ENQUANTO <estado> o sistema DEVE <resposta> |
| Erro | SE <condição indesejada> ENTÃO o sistema DEVE <resposta> |

- Um requisito por critério. Nada de "rapidamente", "adequadamente" ou "de forma amigável".
- Casos de borda também são critérios, normalmente no formato SE/ENTÃO, com exemplos embaixo. Um dos exemplos deve ser o caso difícil (o limite, a entrada que quebra a solução óbvia).
- Descreva o que o usuário vê ou recebe, sem citar tecnologia: "o sistema DEVE mostrar a mensagem 'Cupom expirado'", e não "a API DEVE retornar 422".
- Toda ação que o usuário faz na tela (um botão, um filtro) precisa de um critério dizendo o que acontece depois.
- Se uma imagem de `assets/` mostra a tela esperada, cite a imagem no critério e copie os textos dela letra por letra.
- Numere como **F1, F2, F3...** (F de funcional). O Terça-feira usa **T1, T2...** para os critérios técnicos, e o Quarta-feira planeja pelo menos um teste para cada um.
- Um critério que não dá para imaginar como teste não está pronto.

Atividade grande: divida em **fatias**, cada uma um resultado que alguém consegue ver funcionando (nunca uma camada, como "fazer o banco"). Atividade pequena: uma fatia só.

## Modelo do spec.md

```markdown
# #<iid> — <título da issue>

**Status:** Rascunho | Em revisão | Aprovada
**Aprovada em:** <AAAA-MM-DD — dev: "<as palavras dele>">

## Problema

<No presente, sem solução dentro: o que acontece hoje, quem é afetado, o que isso custa.>

<O que muda para o usuário quando isso estiver pronto.>

## Escopo

**Inclui:**
- ...

**Não inclui:**
| Fora do escopo | Por quê |
| --- | --- |
| ... | ... |

## Regras de negócio

- R1: ...

## Critérios de aceite

### S1: <fatia — o resultado que dá para ver> (P1)

- **F1** — QUANDO ... ENTÃO o sistema DEVE ...
- **F2** — SE ... ENTÃO o sistema DEVE ...
  - <exemplo> → <resultado>; <caso difícil> → <resultado>

## Suposições

| Ambiguidade | O que vamos fazer | Motivo | Confirmada? |
| --- | --- | --- | --- |

## Para o planejamento técnico

- **Precisa do Terça-feira?** sim | não — <motivo em uma linha>
- <perguntas técnicas que apareceram e você não decidiu>

## Dúvidas em aberto

Nenhuma — todas resolvidas ou registradas acima.

## Fontes

- issue.md — <o que ela define>
- ![<imagem>](assets/<arquivo>) — <o que ela mostra>

## Histórico

- <AAAA-MM-DD> — criada
```

## Precisa do Terça-feira?

Marque **sim** quando houver qualquer um destes: endpoint ou contrato novo ou alterado, mudança no banco, integração externa, preocupação de desempenho ou segurança, mais de um módulo envolvido, ou uma decisão de arquitetura. Marque **não** só para ajustes contidos (um texto, uma validação simples, uma regra isolada num lugar que já existe). Na dúvida, marque sim.

## Aprovação

Antes de pedir aprovação: nenhuma dúvida em aberto, todo critério testável, a seção "Para o planejamento técnico" preenchida. Mostre a spec e pare. Quando o dev aprovar, escreva em **Aprovada em** a data e as palavras dele, e mude o status para **Aprovada**. Nunca escreva uma aprovação que ele não deu.

Se algo mudar depois da aprovação, atualize o arquivo, registre em **Histórico** e peça nova aprovação.
