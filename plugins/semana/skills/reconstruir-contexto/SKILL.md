---
name: reconstruir-contexto
description: Monta o contexto de uma implementação que já existe — de uma issue que passou pelo fluxo da semana ou de algo feito antes dele — lendo a pasta da issue, a issue e o MR no GitLab, commits, documentação e código, e registra em docs/<pasta>/contexto.md. Use antes de tirar dúvidas ou planejar ajustes sobre algo já implementado.
---

# Reconstruir o contexto de uma implementação

Antes de responder qualquer coisa ou mexer em algo que já existe, você precisa saber **o que foi feito, onde está e como funciona**. A regra é: o que vale é o que você **encontrou no código e no histórico**, não o que alguém disse.

## 1. Qual implementação

- Peça o número ou o link da issue, se o dev não disser. Se não existir issue, pergunte como ele quer identificar o trabalho (MR, branch, nome da funcionalidade).
- Descubra a pasta raiz do trabalho (a raiz do repositório, ou a pasta que junta vários, como `meu-projeto/`) e quais repositórios a implementação toca.

## 2. Issue que passou pelo fluxo

Se `docs/<NNN>-*/` existe e tem `spec.md`:
1. Leia `issue.md`, `spec.md`, `tech/tech-plan.md`, `tests/test-plan.md`, `adr/`, `impl/pacotes.md`, `impl/revisoes/` (inclusive a revisão final) e `impl/ajustes/`.
2. Confira os commits da branch da issue (`git log <principal>..<branch>`) e, se houver, o MR (`glab mr list --source-branch <branch>`, `glab mr view`).
3. O contexto já está documentado. Só crie `contexto.md` se o dev pedir ou se algo mudou depois da implementação (ajustes feitos fora do fluxo, código alterado por outra issue).

## 3. Implementação de antes do fluxo

Aqui não existe a pasta da issue com spec e planos. Reconstrua:

1. **A issue e o MR no GitLab:** use a skill `issue-gitlab` para buscar a issue e criar a pasta `docs/<NNN>-<palavras>/` com `issue.md`, `assets/` e `adr/`, como em qualquer issue. Procure os MRs ligados a ela (`glab mr list --search "<número ou título>"`, o link na própria issue) e leia a descrição e os comentários.
2. **O histórico:** commits e branches ligados à issue (`git log --all --grep="<número>"`, `git log --all --grep="<palavras do título>"`, branches com o número no nome). Veja quais arquivos cada commit mexeu.
3. **A documentação:** `.md` do projeto que falam do assunto (README, `docs/`, ADRs antigos, wiki versionada). Busque pelos nomes, termos de negócio e endpoints da issue.
4. **O código:** a partir dos arquivos dos commits, siga o fluxo de ponta a ponta: tela → chamada à API → controller → serviço → banco, e de volta. Anote as regras de negócio que encontrar, os contratos (endpoints, campos, erros), as tabelas e os testes que existem.
5. **Os testes:** quais existem para essa funcionalidade, o que provam e o que não está coberto.

Registre tudo em `docs/<pasta>/contexto.md` (modelo abaixo).

## 4. Quando as fontes não batem

Documentação, issue, MR e código podem dizer coisas diferentes. **Não escolha um lado.** Registre a divergência em `contexto.md` e aponte ao dev: o que cada fonte diz, com arquivo e linha ou link. O código mostra o que o sistema **faz**; a issue e a documentação mostram o que **deveria** fazer. Qual dos dois está certo é decisão do dev.

## 5. Modelo do contexto.md

```markdown
# Contexto — #<iid> <título>

**Origem:** fluxo da semana | implementação anterior ao fluxo
**Reconstruído em:** <AAAA-MM-DD>
**Fontes:** issue <link> · MR <link(s)> · commits `<hash>`, `<hash>` · docs <arquivos>

## O que foi implementado
<em 3 a 6 linhas, o comportamento que existe hoje, do ponto de vista do usuário>

## Onde está
| Repositório | Camada | Arquivos |
| --- | --- | --- |
| backend | controller / serviço / repositório | `ProdutoController.java`, ... |
| frontend | página / componentes / chamada à API | `app/produtos/page.tsx`, ... |

## Como funciona
<o fluxo de ponta a ponta, as regras de negócio encontradas, com arquivo e linha>

## Contratos e dados
<endpoints, campos, erros, tabelas e colunas envolvidas>

## Testes existentes
| Teste | O que prova | Repositório |
| --- | --- | --- |
**Sem cobertura:** <o que não tem teste>

## Decisões encontradas
<ADRs, comentários em MR, explicações em commits; com a fonte>

## Divergências entre as fontes
| Assunto | Issue/docs dizem | Código faz | Fonte |
| --- | --- | --- | --- |

## Dúvidas para o dev
- ...
```

Nada de suposição no `contexto.md`: o que você não confirmou vai em **Dúvidas para o dev**.
