---
name: configurar-guards
description: Configura o guard da semana para um projeto — descobre o que é dado sensível e segredo naquele projeto (CPF, CNPJ, matrícula, prontuário, dumps, arquivos de configuração), propõe o .semana/guards.json ao dev e testa as regras. Use quando o dev pedir para configurar, revisar ou ajustar os guards, quando um guard bloquear algo que deveria passar, ou quando o coordenador avisar que o projeto não tem guards.json.
disable-model-invocation: true
---

# Configurar os guards de um projeto

O guard da semana é um hook que roda **antes** de cada leitura de arquivo, escrita e comando de terminal dos agentes, e **depois** de cada comando (para mascarar o que sair). Ele não depende do modelo obedecer: quem bloqueia é a ferramenta.

No Claude Code ele também impõe o papel de cada agente: onde cada um pode escrever (segunda, terça e quarta só em `docs/`; sexta só em `impl/revisoes/`; sábado em `docs/` e `.semana/licoes.md`; explorador só em `/tmp/explorador/`) e quais comandos de escrita do git cada um roda (só o quinta-feira faz commit; só o sábado faz push e abre MR; push forçado, nunca). Esses limites são do fluxo e não mudam por projeto.

Ele já vem com padrões que valem para qualquer projeto (`.env`, chaves, tokens, CPF, CNPJ, cartão). Esta skill adapta o guard ao projeto, porque "dado sensível" muda de um sistema para outro: num sistema escolar é a matrícula e a data de nascimento do aluno; num de saúde, o prontuário; num de RH, o salário.

Script do guard: `${CLAUDE_PLUGIN_ROOT}/skills/configurar-guards/scripts/guard.py` (no Cursor: `~/.agents/skills/configurar-guards/scripts/guard.py`). Nos passos abaixo ele aparece como `guard.py`.

## Regras desta skill

- **Quem decide é o dev.** Você propõe; ele aprova cada grupo de regras.
- **Você não consegue gravar o `.semana/guards.json`.** O próprio guard impede, para que nenhum agente afrouxe a proteção. Você grava `.semana/guards.proposto.json` e o dev aplica com um comando.
- **Não tente ler arquivos protegidos** para "ver o que tem". Se o guard bloquear algo durante a investigação, anote o caminho e siga.
- **Nunca coloque valores reais na configuração.** Ela vai para o git. Exemplos de formato, só com dados inventados.

## Passo 1. Ver o que já vale

```bash
python3 guard.py --mostrar-config
```

Mostra a pasta raiz, as fontes de configuração e as regras efetivas (padrões + `~/.config/semana/guards.json` + `.semana/guards.json`).

## Passo 2. Investigar o projeto

Na pasta raiz e em cada repositório, procure (com busca, sem abrir arquivos protegidos):

1. **Dados pessoais do domínio:** entidades, migrations, DTOs, schemas e tipos com campos como `cpf`, `cnpj`, `rg`, `nis`, `pis`, `cns`, `titulo_eleitor`, `data_nascimento`, `matricula`, `prontuario`, `salario`, `conta`, `agencia`, `endereco`, `telefone`, `email`, `renda`, `biometria`, dados de saúde ou de menores. Anote o **formato** de cada identificador próprio (por exemplo, matrícula `2024A00123`).
2. **Arquivos com dados reais:** dumps (`*.sql`, `*.dump`, `*.bak`), planilhas e exportações (`*.csv`, `*.xlsx`), pastas de backup, logs da aplicação, uploads de usuários.
3. **Segredos fora do `.env`:** `application-*.yml`/`.properties` com senha literal, `settings*.py`, arquivos `*.tfvars`, chaves e certificados em pastas do projeto.
4. **Comandos perigosos:** scripts ou aliases que acessam produção (`psql` com host de produção, `kubectl` no contexto de produção, deploy).
5. **Onde ficam os dados de teste:** pastas de fixtures, seeds e factories. Elas entram em `ignorar_dados_em` para os testes poderem usar CPFs inventados.

## Passo 3. Propor ao dev

Mostre ao dev, em grupos, com a sua recomendação e o motivo de cada item:

1. **Arquivos protegidos** a acrescentar (globs).
2. **Comandos bloqueados** a acrescentar (expressões regulares).
3. **Programas que usam segredos** (`programas_que_usam_segredos`): ferramentas do projeto que recebem um arquivo protegido como opção (`--env-file .env`, `-Dchave=arquivo.p12`) para subir o ambiente ou rodar testes. Já vêm: docker compose, docker run, mvn, gradle. O programa usa o arquivo, e o agente não vê o conteúdo. Como argumento solto (`cat .env`), continua bloqueado.
4. **Saída dos testes** (`mascarar_saida_de_testes`): vem `true`. Se o projeto valida CPF ou CNPJ e as mensagens de falha dos testes ficam ilegíveis com a máscara, proponha `false`: aí só segredos são mascarados na saída dos comandos de teste (`comandos_de_teste`) e nos logs em `/tmp/semana/`. Só faz sentido se os testes usam dados inventados.
5. **Detectores:** quais ligar ou desligar (`email`, `telefone`, `segredo_generico` vêm desligados) e o `minimo` de cada um. O `minimo` é quantos valores diferentes num arquivo bloqueiam a leitura. Na saída do terminal tudo é mascarado, sem mínimo.
6. **Padrões do projeto** (`padroes_personalizados`): nome, regex, mínimo e, se houver, validação (`cpf`, `cnpj` ou `luhn`). Peça ao dev um exemplo **inventado** de cada formato para testar a regex.
7. **Onde os dados de teste vivem** (`ignorar_dados_em`).

Espere a aprovação. Pergunte de novo se a resposta for ambígua.

## Passo 4. Gravar a proposta

Grave `.semana/guards.proposto.json` só com o que o dev aprovou. Formato:

```json
{
  "descricao": "Guards do projeto <nome>. Aprovado pelo dev em <data>.",
  "arquivos_protegidos": ["dumps/**", "**/*.sql.gz", "backend/src/main/resources/application-prod.yml"],
  "comandos_bloqueados": ["\\bpsql\\b.*prod"],
  "detectores": { "email": { "ativo": true, "minimo": 3 } },
  "padroes_personalizados": [
    { "nome": "matricula", "regex": "\\b20\\d{2}[A-Z]\\d{5}\\b", "minimo": 2 }
  ],
  "ignorar_dados_em": ["backend/src/test/resources/seeds/**"],
  "valores_permitidos": []
}
```

- As listas **somam** com os padrões embutidos. Para não herdar os padrões (raro), use `"usar_padroes": false`. Mesmo assim, a proteção dos arquivos do próprio guard continua.
- Um glob sem `/` vale para o nome do arquivo em qualquer pasta (`*.pem`). Com `/`, é relativo à pasta raiz (`dumps/**`). Comece com `~/` para caminhos da home. `!` na frente libera um caminho.

Valide:

```bash
python3 guard.py --verificar-config .semana/guards.proposto.json
```

## Passo 5. Testar

O teste usa a configuração em vigor. Rode agora para conferir os padrões, e de novo depois que o dev aplicar a proposta:

```bash
python3 guard.py --testar <arquivos que devem ser bloqueados> <arquivos que devem passar>
python3 guard.py --testar-comando "<comando que deve ser bloqueado>"
```

Inclua pelo menos um caso que deve passar (um arquivo de código comum, um teste com dados inventados), para ninguém travar o trabalho do dia a dia.

## Passo 6. Entregar ao dev

Diga ao dev:
1. o resumo do que entra (uma linha por grupo);
2. o comando para aplicar, que **só ele** pode rodar:
   ```bash
   mv .semana/guards.proposto.json .semana/guards.json
   ```
3. que o `.semana/guards.json` deve ir para o git, para valer para a equipe toda;
4. onde ver o que foi bloqueado: `~/.local/state/semana-guards/bloqueios.log` (o registro guarda o motivo, nunca o valor).

## Quando um guard bloqueia algo que deveria passar

Não contorne. Mostre ao dev a mensagem do bloqueio e proponha o ajuste mínimo: um `!caminho` em `arquivos_protegidos`, um caminho em `ignorar_dados_em`, um `minimo` maior ou um valor de teste em `valores_permitidos`. Siga os passos 4 a 6.
