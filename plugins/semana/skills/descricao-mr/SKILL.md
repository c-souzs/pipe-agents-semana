---
name: descricao-mr
description: Modelo da descrição de um merge request (MR) do GitLab — resumo visual da mudança, evidência de antes e depois, e o risco do merge (tem volta fácil? qual o alcance?). Use ao escrever a descrição de um MR quando o projeto não tem skill nem template próprio de MR.
metadata:
  source: "Adaptada da skill `pr` de Matt Pocock (github.com/mattpocock/skills, MIT), que por sua vez usa o resumo visual da skill `show-me` de Dex Horthy (HumanLayer). Traduzida e ajustada para MR do GitLab."
---

# Descrição de MR

Use **só quando o projeto não tem** uma skill de mensagem de MR nem um template em `.gitlab/merge_request_templates/`. Regra do projeto sempre vem antes deste modelo.

## Modelo

```markdown
Issue: <link da issue> · MR relacionado: <link do MR do outro repositório, se houver>

## Resumo

<a menor visualização que mostra o ponto principal (veja abaixo)>

## Evidência

- **Antes:** <teste que falhava, saída, ou print da tela>
  **Depois:** <o mesmo teste passando, a saída nova, ou o print novo>
- Testes: <suíte inteira verde · nota da revisão final · teste manual aprovado pelo dev>

## Risco do merge

**Volta fácil?** <sim: dá para reverter sem perda | não: migração de dados, remoção, mudança de contrato>
<opcional: por quê>

**Alcance:** <uma palavra: local, módulo, serviço, consumidores da API, dados>
<opcional: o que pode quebrar além do óbvio>

## O que olhar na revisão

- <arquivos ou decisões em que o revisor deve prestar atenção, com o ADR quando houver>
```

Sem introdução e com pouco texto. Use os termos do domínio do projeto (a spec e o glossário, se houver).

## Resumo: escolha a menor visualização

- **Lógica ou algoritmo:** pseudocódigo.

  ```text
  ao salvar
    se o conteúdo não mudou
      devolve o resultado guardado
    grava o conteúdo novo
    devolve o resultado novo
  ```

- **Fluxo de execução:** árvore de chamadas.

  ```text
  PedidoController.criar
    PedidoService.criar
      ValidadorDeDesconto.validar
      PedidoRepository.salvar
  ```

- **Estrutura de tela:** árvore de componentes, com estado e fronteiras que importam.
- **Responsabilidade de arquivos ou refatoração ampla:** árvore de arquivos rasa.
- **Interação entre partes ou fluxo de dados:** Mermaid (o GitLab desenha).
- **O que mudou numa estrutura que já existe:** `diff` no formato do assunto (árvore de arquivos, árvore de chamadas, componente).
- **Bloco inteiro:** só quando quase tudo é novo, ou quando omitir partes esconderia ordem ou responsabilidade.

Coloque cada visualização ao lado do texto curto que ela apoia. Use uma ou duas; raramente mais.

## Evidência

Mostre que funciona com antes e depois. Print de tela é a melhor evidência quando a mudança é visual. Depois, resultado de execução: o teste que falhava e agora passa (em pseudocódigo, se ajudar), ou a saída do comando. Nunca cole dados reais, segredos ou dados pessoais: use os dados inventados dos testes.

## Risco do merge

- **Volta fácil?** Uma mudança que dá para reverter sem perda é de baixo risco. Migração de dados, remoção de colunas ou arquivos, mudança de contrato com consumidores e qualquer ação destrutiva não têm volta fácil.
- **Alcance:** até onde a mudança pode ter efeito: só a tela, o módulo, outros serviços, quem consome a API, os dados gravados.

## Nunca

- Nenhuma linha de coautoria, assinatura de ferramenta ou de IA ("Co-authored-by", "Gerado com ..."). A descrição é do dev.
