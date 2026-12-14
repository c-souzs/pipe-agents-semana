---
name: relatorio-skills
description: Gera o relatório de uso de skills pelos agentes da semana — quais skills cada agente pré-carrega, quanto pesam no contexto, quantas vezes foram chamadas ou lidas e o que os agentes declararam ter usado, por issue. Só dados, para o dev analisar. Use quando o dev pedir o relatório de skills ou quiser ver como as skills dos agentes estão sendo usadas.
disable-model-invocation: true
---

# Relatório de uso de skills

Este relatório existe para o **dev** analisar as skills dos agentes. Você só gera e entrega: não interprete, não recomende tirar, mover ou manter nenhuma skill, e não altere agentes nem skills por causa dele. Uma skill pouco usada pode ser exatamente a que importa no dia em que for usada.

## De onde vêm os dados

1. **Registro automático:** um hook do plugin anota cada chamada de skill e cada leitura de arquivo de uma skill (o `SKILL.md` ou as referências dela), com a data, o projeto, a issue (pela branch), o agente e a skill. Fica em `~/.local/state/semana/uso-skills.jsonl`, na máquina do dev.
2. **Declaração dos agentes:** cada agente termina o `## Estado` com uma linha `Skills:` dizendo o que usou e quais pré-carregadas não precisou. O coordenador anota essas linhas em `docs/<pasta-da-issue>/skills-usadas.md`. É a única forma de saber se uma skill pré-carregada ajudou, porque ela já entra no contexto sem nenhuma chamada.
3. **Inventário:** os arquivos dos agentes (quais skills cada um pré-carrega) e as skills instaladas (tamanho de cada uma).

## Como gerar

Rode na pasta raiz do projeto:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/relatorio-skills/scripts/uso_skills.py" --relatorio
```

No Cursor, o script fica em `~/.agents/skills/relatorio-skills/scripts/uso_skills.py`.

Opções:
- `--desde AAAA-MM-DD`: só o período a partir dessa data.
- `--todos-os-projetos`: junta o registro de todos os projetos da máquina (as declarações continuam sendo as do projeto atual).
- `--saida ARQUIVO`: outro destino (o padrão é `.semana/relatorio-skills.md`).

Se o dev pedir um período ou outro destino, use as opções. Se não pedir, rode sem opções.

## Como entregar

Diga ao dev, em poucas linhas:
1. onde está o arquivo;
2. o período e quantas issues ele cobre;
3. que o relatório só junta dados, e que a análise é dele.

Não resuma conclusões nem aponte skills "boas" ou "ruins". Se o dev fizer perguntas sobre o relatório, responda com os números que estão nele.

O relatório pode ir ou não para o git: é decisão do dev. O registro automático fica só na máquina dele.
