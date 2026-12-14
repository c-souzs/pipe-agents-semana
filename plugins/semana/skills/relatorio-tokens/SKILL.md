---
name: relatorio-tokens
description: Gera o relatório de consumo de tokens dos agentes da semana — por agente, por issue e por modelo, com entrada, cache e saída. Só dados, para o dev analisar de onde vem o gasto. Use quando o dev pedir o relatório de tokens, de consumo ou de custo dos agentes.
disable-model-invocation: true
---

# Relatório de tokens

Este relatório existe para o **dev** ver de onde vem o gasto de tokens. Você só gera e entrega: não interprete, não recomende trocar modelo nem mudar agente.

## De onde vêm os dados

Um hook do plugin roda quando cada subagente termina (inclusive depois de uma retomada) e ao fim de cada resposta da conversa principal (o coordenador). Ele soma o consumo registrado no histórico daquele agente (entrada, cache e saída, por modelo), descobre a issue pelas pastas `docs/<issue>/` que o agente usou (ou pela branch), e grava só os números em `~/.local/state/semana/uso-tokens.jsonl`. Nenhum texto da conversa é guardado. Funciona no Claude Code; o Cursor não oferece esse dado.

## Como gerar

Rode na pasta raiz do projeto:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/relatorio-tokens/scripts/uso_tokens.py" --relatorio
```

Opções: `--desde AAAA-MM-DD`, `--todos-os-projetos` e `--saida ARQUIVO` (o padrão é `.semana/relatorio-tokens.md`). Use só se o dev pedir.

## Como entregar

Diga ao dev, em poucas linhas: onde está o arquivo, o período, o total e a parte de cada agente no total (a linha "Parte de cada agente" do relatório). Não tire conclusões. Se o dev perguntar algo sobre o relatório, responda com os números que estão nele.
