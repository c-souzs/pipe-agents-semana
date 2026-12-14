# Créditos

As skills abaixo são de terceiros. Foram incluídas com os créditos e as licenças originais, e algumas tiveram ajustes pequenos para este fluxo. Os arquivos de licença que vieram com elas estão nas pastas de cada uma.

A maior parte veio do catálogo [tech-leads-club/agent-skills](https://github.com/tech-leads-club/agent-skills) ([agent-skills.techleads.club](https://agent-skills.techleads.club)). Pelo `LICENSE` do catálogo, o conteúdo das skills é **CC-BY-4.0**, a menos que a própria skill diga outra coisa.

| Skill | Autor / origem | Licença | Alterações |
| --- | --- | --- | --- |
| `tlc-plan` | Tech Leads Club | CC-BY-4.0 | nenhuma (o uso dentro do fluxo é ajustado nos subagentes) |
| `create-adr` | Tech Leads Club | CC-BY-4.0 | nenhuma |
| `modular-design-principles` | catálogo Tech Leads Club | CC-BY-4.0 (padrão do catálogo) | nenhuma |
| `coupling-analysis` | catálogo Tech Leads Club | CC-BY-4.0 (padrão do catálogo) | nenhuma |
| `spec-driven-eval` | Waldemar Neto ([github.com/waldemarnt](https://github.com/waldemarnt)), via catálogo Tech Leads Club | CC-BY-4.0 | nenhuma (o uso é ajustado na skill `revisar-pacote`) |
| `the-fool` | [github.com/Jeffallan](https://github.com/Jeffallan), via catálogo Tech Leads Club | CC-BY-4.0 | nenhuma |
| `coding-guidelines` | ale (baseado nas "Karpathy Guidelines"), via catálogo Tech Leads Club | CC-BY-4.0 (padrão do catálogo) | seção 5 ("The Smallest Complete Change") acrescentada, adaptada do Ponytail (MIT, ver abaixo) |
| `react-best-practices` | Vercel, via catálogo Tech Leads Club | MIT | nenhuma |
| `react-composition-patterns` | Vercel, via catálogo Tech Leads Club | MIT | nenhuma |
| `web-accessibility` | web-quality-skills, via catálogo Tech Leads Club | MIT | nenhuma |
| `security-best-practices` | [github.com/openai/skills](https://github.com/openai/skills), via catálogo Tech Leads Club | Apache 2.0 (`LICENSE.txt` na pasta) | nenhuma |
| `security-threat-model` | [github.com/openai/skills](https://github.com/openai/skills), via catálogo Tech Leads Club | Apache 2.0 (`LICENSE.txt` na pasta) | nenhuma |
| `diagnosing-bugs` | Matt Pocock, [github.com/mattpocock/skills](https://github.com/mattpocock/skills) | MIT (`LICENSE` na pasta) | nenhuma (o uso é ajustado nas skills `implementar` e `ajustes-e-entrega`) |
| `descricao-mr` | adaptada da skill `pr` de Matt Pocock ([github.com/mattpocock/skills](https://github.com/mattpocock/skills)), que usa o resumo visual da skill `show-me` de Dex Horthy ([HumanLayer](https://github.com/humanlayer/humanlayer)) | MIT (`LICENSE` na pasta) | traduzida e ajustada para MR do GitLab, sem coautoria |

## Ideias incorporadas em skills deste projeto

Trechos adaptados, não as skills inteiras:

| De onde | O que entrou | Onde |
| --- | --- | --- |
| [Ponytail](https://github.com/DietrichGebert/ponytail), DietrichGebert (MIT) | a "escada" da menor mudança completa, o "nunca cortar" e a regra de bug nos chamadores; da revisão: caso concreto por achado, chamadores além do diff, carga assumida | `coding-guidelines`, `revisar-pacote` |
| [`tdd`](https://github.com/mattpocock/skills), Matt Pocock (MIT) | teste tautológico, mock que mente, teste preso à implementação | `test-plan`, `revisar-pacote` |
| [`code-review`](https://github.com/mattpocock/skills), Matt Pocock (MIT), a partir do catálogo de *code smells* de Martin Fowler (*Refactoring*) | lista de *code smells* como sugestões | `revisar-pacote` |
| [`grilling`](https://github.com/mattpocock/skills), Matt Pocock (MIT) | perguntas em rodadas pela "fronteira", fatos descobertos em vez de perguntados | `spec-funcional`, `terca-feira` |
| [`retro`](https://github.com/mattpocock/skills), Matt Pocock (MIT) | regra mecânica vira verificação automática | `retrospectiva` |

Licença MIT (Matt Pocock e DietrichGebert): permite uso, cópia e modificação, mantendo o aviso de copyright e a licença. Os textos estão em `licencas/` e nas pastas `diagnosing-bugs/` e `descricao-mr/`.

As demais skills (`iniciar`, `issue-gitlab`, `spec-funcional`, `test-plan`, `implementar`, `revisar-pacote`, `reconstruir-contexto`, `ajustes-e-entrega`, `configurar-guards`, `retrospectiva`, `relatorio-skills`, `relatorio-tokens`, `planejar`, `plano-de-issues`, `subtarefas`) e os subagentes foram escritos para este projeto.

Atribuição CC-BY-4.0: <https://creativecommons.org/licenses/by/4.0/>
