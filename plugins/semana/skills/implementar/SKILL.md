---
name: implementar
description: Implementa uma issue pacote por pacote, a partir do tests/test-plan.md — branch da issue, testes primeiro (falhando), código até passar, revisão do sexta-feira em loop até não haver bloqueantes, e commit local por pacote. Use sempre que for implementar uma issue, um pacote ou um pacote de ajuste.
---

# Implementar por pacotes

Cada pacote passa por este ciclo, sem pular etapa:

```
branch → testes → falham? → código → todos passam? → revisão (sexta-feira, via coordenador)
                                                          │
                       ┌──── bloqueantes? corrige ←───────┤
                       └──────────────→ revisão de novo   │
                                                          ↓
                                             aprovado → commit → próximo pacote
```

## 0. Antes do primeiro pacote

1. **Pasta da issue:** `docs/<NNN>-<palavras>/` na pasta raiz do trabalho (a raiz do repositório, ou a pasta que junta vários repositórios, como `meu-projeto/`).
2. **Precisa estar aprovado:** `spec.md`, `tech/tech-plan.md` (quando a spec diz que precisa do Terça-feira) e `tests/test-plan.md`. Faltou aprovação: pare e avise o dev.
3. **Pacotes:** estão na seção `## Pacotes` do `test-plan.md` (exemplo: `P1 = S1 [back]: TC-01 a TC-06`). Siga a ordem dela. Se a seção não existir, pare e peça ao dev que o Quarta-feira complete o plano.
4. **Leia uma vez, no primeiro pacote,** as skills e regras do projeto: em cada repositório que o pacote toca, na pasta raiz do trabalho e as de `~/.claude/skills/` que citam o projeto (`.claude/skills/`, `.agents/skills/`, `CLAUDE.md`, `AGENTS.md`): arquitetura, qualidade (Sonar), padrão de testes, padrão de commit e de MR. Anote no `pacotes.md`, em poucas linhas, as regras que valem para os pacotes, para não reler tudo a cada pacote.
6. **A cada pacote, leia só o que ele usa** (economia de contexto): a linha dele em `## Pacotes`, os TC dele no `test-plan.md`, os critérios F e T que esses TC citam (no `spec.md` e no `tech-plan.md`, só essas seções) e os ADRs que tratam do que o pacote toca. Os documentos inteiros ficam para quando algo não fechar: aí leia a seção que falta, não o arquivo todo.
5. **Arquivo de status:** crie ou atualize `docs/<pasta>/impl/pacotes.md` (modelo no fim). É por ele que você retoma se a conversa cair: leia antes de qualquer coisa.

## Saída de testes, build e lint (economia de contexto)

Saída de comando é o que mais enche o contexto. Nunca deixe uma suíte, um build ou um lint despejar a saída inteira na conversa:

1. Mande a saída completa para um arquivo de log, fora dos repositórios:
   `mkdir -p /tmp/semana/<pasta-da-issue> && <comando> > /tmp/semana/<pasta-da-issue>/<pacote>-<etapa>.log 2>&1; echo "saida=$?"`
2. Leia só o que decide: o código de saída, o resumo final (`tail -n 40`) e, se falhou, os testes que falharam com o trecho do erro (`rg -n "FAIL|ERROR|Tests run:|failed|✕" <log> | head -40` e algumas linhas ao redor do primeiro erro).
3. Precisa de mais? Leia trechos do log com busca, nunca o arquivo inteiro. Log grande para filtrar é tarefa do `explorador`.
4. No `pacotes.md` e no que devolve, cite o caminho do log e o resumo, não a saída.

## Ambiente

Use os comandos da seção **Ambiente de testes** do `test-plan.md` para subir o que os testes precisam (banco, serviços). Suba antes de rodar a suíte e derrube no fim do pacote, se foi você quem subiu. Nunca aponte para produção. Se o ambiente não subir, mande o log para `/tmp/semana/`, leia só o erro e, se não for algo do pacote, pare e avise o dev.

## Dados simulados (trilha front)

Nos pacotes da trilha front, a API ainda não existe. A tela é feita com dados simulados, **sem criar arquivos de mock**:
- Crie uma **constante no próprio arquivo** que exibe os dados (o componente da tabela, do mapa, do formulário), com o nome `MOCK_<NOME>` e o comentário `// MOCK-INTEGRACAO` na linha de cima. A tela consome essa constante para se popular.
- **Mesmo formato do contrato:** os campos, os tipos e os valores possíveis vêm da `## Surface` do tech-plan. Use o tipo do contrato na constante, se o projeto tiver tipos (`const MOCK_CATEGORIAS: Categoria[] = [...]`).
- **Pequena:** só os itens que mostram os estados da tela (uns 3 a 5: um normal, um com texto longo, um com campo opcional vazio). Lista vazia, carregando e erro se testam nos testes.
- **Dados inventados**, nunca reais.
- **Troca fácil:** escreva a tela para que a origem dos dados mude num lugar só. Na integração, apagar a constante e ligar a chamada à API deve ser uma mudança pequena.
- O serviço ou hook de chamada à API pode ser criado já seguindo o contrato, mas a tela só passa a usá-lo na integração.
- Os testes do front não usam a constante: simulam a API dentro dos testes, no estilo que o repositório já usa.

**Registro de cada trilha:** com duas trilhas rodando ao mesmo tempo, cada quinta-feira registra os seus pacotes num arquivo só dela, `impl/pacotes-back.md` ou `impl/pacotes-front.md` (mesmo modelo do `pacotes.md`), para os dois não editarem o mesmo arquivo ao mesmo tempo. No pacote de integração, junte os dois no `impl/pacotes.md`.

**Mudou o contrato?** Se, no back, você perceber que o contrato precisa mudar, não mude por conta própria: devolva `## Para o dev` com a mudança e o motivo. O coordenador decide com o dev, e a mudança entra no registro "Mudanças no contrato" do tech-plan.

## Pacote de integração (PI)

1. Procure todos os dados simulados, nos dois repositórios: `rg -n "MOCK-INTEGRACAO|MOCK_[A-Z_]+"`.
2. Apague cada constante e ligue a tela ao serviço ou hook da API.
3. Ajuste o que divergiu entre o que o front esperava e o que o back entrega. Se a divergência for no contrato, siga o registro de mudanças: a correção vai para o lado que se afastou do contrato aprovado. Na dúvida, pergunte ao dev.
4. Suba o back localmente (comandos da seção Ambiente de testes) e rode os testes de integração do pacote e as suítes inteiras dos dois repositórios.
5. Rode a busca do passo 1 de novo: ela tem de voltar vazia. Registre no `pacotes.md`.
6. Um commit por repositório, como em qualquer pacote.

## 1. Branch

- Nome: **o mesmo da pasta da issue**, sem prefixo. Exemplo: pasta `docs/042-adicionar-filtro-por/` → branch `042-adicionar-filtro-por`.
- Crie em **cada repositório que a issue toca**, a partir da branch principal atualizada (a branch padrão do remoto: `git symbolic-ref refs/remotes/origin/HEAD`, ou `main`/`develop` conforme o repositório). Se a branch já existir, só troque para ela.
- Antes de trocar de branch, o repositório precisa estar limpo (`git status`). Se houver mudanças que não são suas, pare e pergunte ao dev. Nunca descarte, guarde (stash) ou sobrescreva mudanças de outra pessoa.
- Nunca trabalhe direto na branch principal.

## 2. Testes primeiro

- Escreva **só** os testes do pacote (os TC listados nele), como o `test-plan.md` descreve: mesma entrada, mesma saída esperada, mesmos mocks. Siga as pastas, os nomes e o estilo de teste do repositório.
- Não escreva código de produção nesta etapa. Só o mínimo para o teste compilar, quando a linguagem exige (assinatura vazia, classe sem lógica), e nada além disso.
- Rode os testes do pacote e confirme que **todos falham pelo motivo certo**: o comportamento ainda não existe. Teste que passa antes do código está errado ou não testa nada: corrija o teste ou, se o plano estiver errado, pare e pergunte ao dev. Falha por erro de configuração, import ou ambiente não conta como "falhou": resolva antes.
- Registre no `pacotes.md` os arquivos de teste e o resumo da execução que falhou.

**A partir daqui os testes estão congelados.** Você não altera, apaga, pula (`@Disabled`, `.skip`) nem enfraquece um teste para fazer passar. Exceções:
- o revisor apontou o teste como fraco: você pode **fortalecer** (nunca afrouxar), e registra a mudança;
- você acha que um teste contradiz a spec ou o plano: pare e pergunte ao dev. Não decida sozinho.

## 3. Código

- Implemente o mínimo para os testes do pacote passarem, seguindo o `tech-plan.md` (contrato, camadas, dados) e as regras do repositório (arquitetura, Sonar, padrões). Siga a skill `coding-guidelines`. No front React/Next.js, siga também a `react-best-practices`.
- O passo a passo técnico é seu: monte um plano curto do pacote antes de mexer no código e siga.
- Mexa só no que o pacote pede. Nada de refatorar código vizinho, mudar formatação de arquivos que não são do pacote ou adiantar outro pacote.
- Ao terminar, rode:
  1. os testes do pacote: **todos passando**;
  2. a suíte inteira de testes do repositório: **nenhum teste que já passava pode quebrar**;
  3. build e lint, se o projeto tiver.
  Se algo falhar, corrija antes da revisão. Não peça revisão de código vermelho.

## 4. Revisão (loop com o sexta-feira)

1. Atualize o `pacotes.md`: status `em revisão`, rodada `N`.
2. Pare e devolva ao coordenador:

   ```
   ## Pronto para revisão
   Pacote: P1 · Rodada: 1 · Issue: 042
   Branch: `042-adicionar-filtro-por` em meu-projeto-backend
   Testes: TC-01 a TC-06 passando · suíte inteira verde · build e lint ok
   O que mudou nesta rodada: <resumo curto>
   ```

3. O coordenador chama o sexta-feira, que grava o relatório em `docs/<pasta>/impl/revisoes/P1-r1.md`, e depois te retoma com o caminho dele.
4. Leia o relatório inteiro.
   - **Aprovado (sem bloqueantes):** vá para o commit. As sugestões não bloqueiam: registre no `pacotes.md` e siga.
   - **Bloqueantes:** corrija cada um, rode de novo os testes do pacote e a suíte inteira, registre o que fez para cada bloqueante e peça a rodada `N+1`.
   - Se discordar de um bloqueante, explique o motivo na mensagem da próxima rodada. Se continuarem discordando, quem decide é o dev.
5. **Limite de 3 rodadas.** Se a rodada 3 ainda tiver bloqueantes, pare: escreva ao dev o que ficou aberto e por quê, e espere.

## 5. Commit

Só depois de **todos os testes passando** e do **sexta-feira aprovar**.

- Um commit por pacote, em cada repositório que o pacote mexeu, com os testes e o código juntos.
- **Sem coautoria, nunca:** nenhuma linha `Co-authored-by`, assinatura de ferramenta ou de IA ("Gerado com ...") na mensagem do commit. Pode violar as regras do cliente do projeto. O guard bloqueia o commit que tiver isso.
- **Mensagem:** procure uma skill do projeto para mensagem de commit ou de MR e siga. Se não houver, siga o padrão do `git log` do repositório (exemplo: Conventional Commits). Se não houver padrão nenhum, escreva livremente, curto, citando a issue e o pacote (exemplo: `feat(#42): P1 filtro por categoria no back`).
- Revise o que vai entrar (`git status`, `git diff --staged`): só arquivos do pacote, nenhum segredo, nenhum arquivo gerado por engano.
- Rode os hooks do projeto normalmente. Nunca use `--no-verify`.
- **Nunca** `git push`, nunca force, nunca reescreva histórico. Mandar para o GitLab e abrir MR são decisões do dev.
- Registre o hash do commit no `pacotes.md` e passe para o próximo pacote.

## 6. Revisão final

Quando o último pacote for aprovado e commitado:

1. Rode de novo a suíte inteira, o build e o lint em cada repositório da issue.
2. Atualize o `pacotes.md` (seção `## Revisão final`, rodada 1) e devolva ao coordenador:

   ```
   ## Pronto para revisão final
   Issue: 042 · Branch `042-adicionar-filtro-por` em meu-projeto-backend e meu-projeto-frontend
   Pacotes: P1..P4 commitados · suíte inteira verde em cada repositório
   ```

3. O coordenador chama o sexta-feira, que revisa a branch inteira e grava `impl/revisoes/final-rN.md`, e te retoma com o resultado.
   - **Aprovado:** vá para o passo 4.
   - **Bloqueantes:** corrija cada um seguindo as mesmas regras dos pacotes (testes congelados, nada fora do que foi apontado), rode os testes, faça **commits novos** na branch (nunca reescreva os commits dos pacotes; mensagem no padrão do projeto, citando a revisão final) e peça a rodada seguinte.
   - **Limite de 2 rodadas** na revisão final. Se a rodada 2 ainda tiver bloqueantes, pare e escreva ao dev o que ficou aberto.
4. Devolva ao coordenador `## Implementação concluída` com um resumo curto para o dev: pacotes, commits por repositório, nota da revisão final e sugestões que ficaram de fora. O coordenador chama o sábado para o roteiro do teste manual.

## Atualizar a branch (antes do MR)

Só quando o coordenador pedir, com a aprovação do dev e o método (rebase ou merge):
1. Árvore limpa; `git fetch origin`.
2. Rebase (`git rebase origin/<principal>`) ou merge (`git merge origin/<principal>`), como o dev aprovou. Se a branch já foi enviada (MR aberto), só merge: rebase exigiria push forçado, que nenhum agente faz.
3. Conflito: resolva só o que for óbvio (os dois lados mudaram coisas diferentes). Se a resolução exigir decidir o comportamento, pare e pergunte ao dev. Nunca descarte mudança da branch principal para fazer o seu código passar.
4. Rode a suíte inteira, o build e o lint (saída nos logs de `/tmp/semana/`). Tudo verde antes de devolver.
5. Devolva o que mudou: quantos commits entraram, conflitos e como foram resolvidos, resultado da suíte. Nunca faça push: quem envia é o sabado.

## Pacote de ajuste

Depois do teste manual, um ajuste pequeno chega como **pacote de ajuste** (`AJ-01`, `AJ-02`...), descrito em `docs/<pasta>/impl/ajustes/AJ-NN.md`. Ele segue o mesmo ciclo: teste que prova o ajuste (falhando) → código → revisão → commit.

**Pacote de bug (teste de regressão).** Quando o `AJ-NN.md` é de tipo bug:
1. Escreva primeiro o teste `[regressão]` descrito nele, no nível indicado. O nome do teste descreve a regra de negócio ("não aplica desconto em pedido cancelado"), não o número do bug.
2. Rode no código **sem a correção** e confirme que ele falha **pelo motivo do bug**: a asserção da regra falha com o valor errado que o dev viu. Falha de compilação, de configuração ou de mock não conta. Guarde o log dessa execução (`/tmp/semana/<pasta>/AJ-NN-regressao-antes.log`) e registre no `pacotes.md` o resumo da falha.
3. Se você não conseguir reproduzir o bug num teste, pare e pergunte ao dev. Não corrija um bug que você não reproduziu.
4. Corrija o código e rode de novo: o teste de regressão passa e a suíte inteira continua verde. Guarde o log (`AJ-NN-regressao-depois.log`).
5. O teste de regressão nunca é apagado nem afrouxado depois. Ele fica na suíte para o bug não voltar.

**Bug difícil: skill `diagnosing-bugs`.** Quando a causa não é óbvia (o bug é intermitente, a reprodução no teste não sai na primeira tentativa, ou há mais de um suspeito), carregue a skill `diagnosing-bugs` e siga as fases dela antes de corrigir: montar um ciclo rápido que reproduz o bug, reduzir o caso, levantar de 3 a 5 hipóteses verificáveis, instrumentar com logs marcados e removê-los no fim. Ajustes para o nosso fluxo:
- O ciclo dela vira o teste `[regressão]` do passo 1, quando existe um ponto certo no código para ele. Se não existir, isso é um achado: registre no `pacotes.md` e pergunte ao dev.
- "Mostrar as hipóteses ao usuário": registre a lista no `pacotes.md` e siga. Só pare em `## Para o dev` se precisar de acesso, de um artefato capturado ou de uma decisão.
- Instrumentação temporária em produção, nunca. Ciclo que exige uma pessoa (o script `hitl-loop` da skill): devolva ao coordenador em `## Para o dev` o caminho do script, para o dev rodar.
- A hipótese que se confirmou vai na mensagem do commit, sem dados reais.

Ajuste que muda critério de aceite, contrato, dados ou escopo não é pequeno: pare e avise o dev, porque ele volta para o fluxo da semana.

## Modelo do impl/pacotes.md

```markdown
# Implementação — #<iid> <título>

**Branch:** `<pasta-da-issue>` em <repositórios>

| Pacote | Escopo | Testes | Status | Rodadas | Commit |
| --- | --- | --- | --- | --- | --- |
| P1 | S1 [back] | TC-01..TC-06 | aprovado | 2 | `a1b2c3d` (backend) |
| P2 | S1 [front] | TC-07..TC-10 | em revisão | 1 | — |

Status: pendente · testes escritos (falhando) · código pronto · em revisão · aprovado · commitado · parado (motivo)

## P1

- **Testes:** `src/test/java/.../ProdutoServiceTest.java` — falharam: 6/6 (comportamento ausente)
- **Rodada 1:** 2 bloqueantes (revisoes/P1-r1.md) — corrigidos: ...
- **Rodada 2:** aprovado
- **Sugestões não aplicadas:** ...

## Revisão final

- **Rodada 1:** 1 bloqueante (revisoes/final-r1.md) — corrigido em `d4e5f6a`
- **Rodada 2:** aprovada, nota 0,96
```
