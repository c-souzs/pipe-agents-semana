#!/usr/bin/env python3
"""Guard da semana: impede que os agentes leiam segredos e dados sensíveis.

Roda como hook do Claude Code (plugin) e do Cursor (hooks.json). Só usa a
biblioteca padrão do Python 3.8+.

Configuração, somada nesta ordem (listas se somam, detectores se sobrescrevem):
  1. padrões embutidos neste arquivo;
  2. ~/.config/semana/guards.json   (do dev, vale para todos os projetos);
  3. <pasta raiz>/.semana/guards.json (do projeto, vai para o git).

Uso pelo dev:
  python3 guard.py --mostrar-config            configuração efetiva
  python3 guard.py --verificar-config ARQUIVO  valida um guards.json
  python3 guard.py --testar ARQUIVO...         diz se a leitura seria bloqueada
  python3 guard.py --testar-comando "cat .env" diz se o comando seria bloqueado
"""
import glob as globmod
import json
import os
import re
import shlex
import sys
import time

VERSAO = 1
LIMITE_BYTES = 5 * 1024 * 1024
NOME_CONFIG = os.path.join(".semana", "guards.json")
CONFIG_USUARIO = os.path.join("~", ".config", "semana", "guards.json")

# ---------------------------------------------------------------- padrões

PADROES = {
    # Arquivos que o agente não lê nem escreve (globs no estilo .gitignore; "!" libera).
    "arquivos_protegidos": [
        ".env", ".env.*", "!.env.example", "!.env.sample", "!.env.template", "!.env.dist",
        "*.pem", "*.key", "*.p12", "*.pfx", "*.jks", "*.keystore", "*.kdbx",
        "id_rsa*", "id_ed25519*", "id_ecdsa*", "!*.pub",
        ".git-credentials", ".netrc", ".npmrc", ".pypirc", "*.tfstate", "*.tfstate.backup",
        "credentials.json", "service-account*.json", "secrets.yml", "secrets.yaml",
        "~/.ssh/**", "~/.aws/credentials", "~/.config/gh/hosts.yml",
        "~/.config/glab-cli/config.yml", "~/.docker/config.json", "~/.kube/config",
        "~/.gnupg/**", "~/.password-store/**",
    ],
    # Arquivos que o agente pode ler, mas não pode alterar (a própria proteção).
    "arquivos_somente_leitura": [
        ".semana/guards.json", "~/.config/semana/guards.json",
        ".claude/settings.json", ".claude/settings.local.json", "~/.claude/settings.json",
        "~/.claude/plugins/**", ".cursor/hooks.json", "~/.cursor/hooks.json",
        "~/.agents/skills/configurar-guards/**",
    ],
    # Comandos de terminal bloqueados (expressões regulares).
    "comandos_bloqueados": [
        r"(^|[;&|(]\s*)(env|printenv)\s*($|[;&|)>])",
        r"(^|[;&|(]\s*)printenv\b",
        r"\bexport\s+-p\b",
        r"\bdeclare\s+-[a-zA-Z]*[px]",
        r"(^|[;&|(]\s*)set\s*($|[;&|)>])",
        r"\bcompgen\s+-[ev]\b",
        r"/proc/[^\s/]+/environ",
        r"\bgh\s+auth\s+token\b",
        r"\bglab\s+auth\s+status\b.*(-t\b|--show-token)",
        r"\baws\s+configure\s+(get|export-credentials)\b",
        r"\bgcloud\s+auth\s+(print-access-token|print-identity-token)\b",
        r"\bkubectl\s+(get|describe)\s+secrets?\b",
    ],
    # Detecção de dados sensíveis no conteúdo. "minimo": quantos valores
    # diferentes bloqueiam a leitura de um arquivo (na saída de comandos, tudo é mascarado).
    "detectores": {
        "cpf": {"ativo": True, "minimo": 2},
        "cnpj": {"ativo": True, "minimo": 2},
        "cartao": {"ativo": True, "minimo": 1},
        "chave_privada": {"ativo": True, "minimo": 1},
        "token_de_acesso": {"ativo": True, "minimo": 1},
        "jwt": {"ativo": True, "minimo": 1},
        "email": {"ativo": False, "minimo": 5},
        "telefone": {"ativo": False, "minimo": 5},
        "segredo_generico": {"ativo": False, "minimo": 1},
    },
    # Detectores próprios do projeto: [{"nome", "regex", "minimo", "validar"?}]
    # "validar" pode ser "cpf", "cnpj" ou "luhn".
    "padroes_personalizados": [],
    # Onde dados pessoais de teste são esperados: a busca de dados pessoais
    # (não a de segredos) é ignorada nesses caminhos.
    "ignorar_dados_em": [
        "**/test/**", "**/tests/**", "**/__tests__/**", "**/spec/**", "**/fixtures/**",
        "**/__mocks__/**", "*.test.*", "*.spec.*", "*Test.java", "*Tests.java", "*IT.java",
        "docs/*/tests/**",
    ],
    # Valores de teste que nunca contam como dado sensível.
    "valores_permitidos": [
        "4111111111111111", "4242424242424242", "5555555555554444", "5105105105105100",
        "378282246310005", "6011111111111117", "4000056655665556",
    ],
}

DADOS_PESSOAIS = {"cpf", "cnpj", "cartao", "email", "telefone"}

# ------------------------------------------------------------ validadores


def so_digitos(s):
    return re.sub(r"\D", "", s)


def cpf_valido(valor):
    d = so_digitos(valor)
    if len(d) != 11 or d == d[0] * 11:
        return False
    nums = [int(c) for c in d]
    for n in (9, 10):
        soma = sum(nums[i] * (n + 1 - i) for i in range(n))
        dv = (soma * 10) % 11 % 10
        if dv != nums[n]:
            return False
    return True


def cnpj_valido(valor):
    s = re.sub(r"[^0-9A-Za-z]", "", valor).upper()
    if len(s) != 14 or not s[12:].isdigit() or s == s[0] * 14:
        return False
    vals = [ord(c) - 48 for c in s]
    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    pesos2 = [6] + pesos1
    for pesos, pos in ((pesos1, 12), (pesos2, 13)):
        r = sum(v * p for v, p in zip(vals[:pos], pesos)) % 11
        dv = 0 if r < 2 else 11 - r
        if dv != vals[pos]:
            return False
    return True


def luhn_valido(valor):
    d = so_digitos(valor)
    if not 13 <= len(d) <= 19:
        return False
    total = 0
    for i, c in enumerate(reversed(d)):
        n = int(c)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def cartao_valido(valor):
    d = so_digitos(valor)
    return luhn_valido(d) and re.match(r"^(4|5[1-5]|2[2-7]|3[47]|6)", d) is not None


VALIDADORES = {"cpf": cpf_valido, "cnpj": cnpj_valido, "luhn": luhn_valido}

REGEX_EMBUTIDOS = {
    "cpf": [(r"(?<![\w./-])\d{3}\.\d{3}\.\d{3}-\d{2}(?![\w/]|\.\d|-\d)", cpf_valido),
            (r"(?<![\w.])\d{11}(?![\w])", cpf_valido)],
    "cnpj": [(r"(?<![\w./-])[0-9A-Z]{2}\.[0-9A-Z]{3}\.[0-9A-Z]{3}/[0-9A-Z]{4}-\d{2}(?![\w])", cnpj_valido),
             (r"(?<![\w.])\d{14}(?![\w])", cnpj_valido)],
    "cartao": [(r"(?<![\w.])(?:\d[ -]?){12,18}\d(?![\w])", cartao_valido)],
    "chave_privada": [(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----", None)],
    "token_de_acesso": [
        (r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b", None),
        (r"\bgh[pousr]_[A-Za-z0-9]{36,}\b", None),
        (r"\bgithub_pat_[A-Za-z0-9_]{40,}\b", None),
        (r"\bglpat-[A-Za-z0-9_-]{20,}\b", None),
        (r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b", None),
        (r"\bAIza[0-9A-Za-z_-]{35}\b", None),
        (r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}\b", None),
        (r"\b(?:sk|rk)_live_[A-Za-z0-9]{20,}\b", None),
    ],
    "jwt": [(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}", None)],
    "email": [(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", None)],
    "telefone": [(r"(?<![\w])(?:\+?55\s?)?\(?\d{2}\)?\s?9?\d{4}[-\s]?\d{4}(?![\w])", None)],
    "segredo_generico": [
        (r"(?i)\b(?:password|passwd|senha|secret|api[_-]?key|access[_-]?token|client[_-]?secret)\b"
         r"\s*[:=]\s*[\"'](?!\$\{|\{\{|<)[^\"'\s]{8,}[\"']", None),
    ],
}

# ---------------------------------------------------------------- config


class ErroConfig(Exception):
    pass


def ler_json(caminho):
    with open(caminho, encoding="utf-8") as f:
        try:
            dados = json.load(f)
        except ValueError as e:
            raise ErroConfig("%s não é um JSON válido: %s" % (caminho, e))
    if not isinstance(dados, dict):
        raise ErroConfig("%s deve conter um objeto JSON" % caminho)
    return dados


def validar_config(dados, origem):
    listas = ("arquivos_protegidos", "arquivos_somente_leitura", "comandos_bloqueados",
              "ignorar_dados_em", "valores_permitidos")
    conhecidas = set(listas) | {"usar_padroes", "detectores", "padroes_personalizados", "versao",
                                "descricao", "$comentario"}
    for chave in dados:
        if chave not in conhecidas and not chave.startswith("_"):
            raise ErroConfig("%s: chave desconhecida '%s'" % (origem, chave))
    for chave in listas:
        if chave in dados and not (isinstance(dados[chave], list) and all(isinstance(x, str) for x in dados[chave])):
            raise ErroConfig("%s: '%s' deve ser uma lista de textos" % (origem, chave))
    for rx in dados.get("comandos_bloqueados", []):
        try:
            re.compile(rx)
        except re.error as e:
            raise ErroConfig("%s: regex inválida em comandos_bloqueados '%s': %s" % (origem, rx, e))
    det = dados.get("detectores", {})
    if not isinstance(det, dict):
        raise ErroConfig("%s: 'detectores' deve ser um objeto" % origem)
    for nome, v in det.items():
        if nome not in REGEX_EMBUTIDOS:
            raise ErroConfig("%s: detector desconhecido '%s' (use padroes_personalizados)" % (origem, nome))
        if not isinstance(v, (bool, dict)):
            raise ErroConfig("%s: detector '%s' deve ser true/false ou {ativo, minimo}" % (origem, nome))
    pp = dados.get("padroes_personalizados", [])
    if not isinstance(pp, list):
        raise ErroConfig("%s: 'padroes_personalizados' deve ser uma lista" % origem)
    for p in pp:
        if not isinstance(p, dict) or "nome" not in p or "regex" not in p:
            raise ErroConfig("%s: cada padrão personalizado precisa de 'nome' e 'regex'" % origem)
        try:
            re.compile(p["regex"])
        except re.error as e:
            raise ErroConfig("%s: regex inválida no padrão '%s': %s" % (origem, p["nome"], e))
        if p.get("validar") and p["validar"] not in VALIDADORES:
            raise ErroConfig("%s: 'validar' do padrão '%s' deve ser cpf, cnpj ou luhn" % (origem, p["nome"]))


def juntar(base, extra):
    if extra.get("usar_padroes") is False:
        base = {k: ([] if isinstance(v, list) else {}) for k, v in base.items()}
        # a própria proteção nunca é desligada
        base["arquivos_somente_leitura"] = list(PADROES["arquivos_somente_leitura"])
    out = {k: (list(v) if isinstance(v, list) else dict(v)) for k, v in base.items()}
    for chave, valor in extra.items():
        if isinstance(valor, list) and chave in out:
            out[chave] = out[chave] + valor
        elif chave == "detectores":
            for nome, cfg in valor.items():
                atual = dict(out["detectores"].get(nome, {"ativo": True, "minimo": 1}))
                if isinstance(cfg, bool):
                    atual["ativo"] = cfg
                else:
                    atual.update(cfg)
                out["detectores"][nome] = atual
    return out


def raiz_do_projeto(entrada=None):
    for var in ("CLAUDE_PROJECT_DIR", "CURSOR_PROJECT_DIR"):
        if os.environ.get(var):
            return os.path.realpath(os.environ[var])
    if entrada:
        raizes = entrada.get("workspace_roots") or []
        if raizes:
            return os.path.realpath(raizes[0])
        if entrada.get("cwd"):
            return os.path.realpath(entrada["cwd"])
    return os.path.realpath(os.getcwd())


def carregar_config(raiz):
    cfg = juntar(PADROES, {})
    fontes = []
    for caminho in (os.path.expanduser(CONFIG_USUARIO), os.path.join(raiz, NOME_CONFIG)):
        if os.path.isfile(caminho):
            dados = ler_json(caminho)
            validar_config(dados, caminho)
            cfg = juntar(cfg, dados)
            fontes.append(caminho)
    return cfg, fontes

# ------------------------------------------------------------- caminhos


def glob_para_regex(padrao):
    i, out = 0, ""
    while i < len(padrao):
        c = padrao[i]
        if padrao.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
            continue
        if padrao.startswith("**", i):
            out += ".*"
            i += 2
            continue
        out += {"*": "[^/]*", "?": "[^/]"}.get(c, re.escape(c))
        i += 1
    return re.compile("^" + out + "$")


def casa_padrao(padrao, abs_path, rel_path):
    if padrao.startswith("~/") or padrao.startswith("/"):
        alvo = os.path.expanduser(padrao)
        return glob_para_regex(alvo).match(abs_path) is not None
    rx = glob_para_regex(padrao)
    if "/" not in padrao.rstrip("/"):
        return rx.match(os.path.basename(abs_path)) is not None
    return rel_path is not None and rx.match(rel_path) is not None


def casa_lista(padroes, caminho, raiz):
    abs_path = os.path.realpath(os.path.expanduser(caminho))
    rel = os.path.relpath(abs_path, raiz) if (abs_path + "/").startswith(raiz.rstrip("/") + "/") else None
    resultado = None
    for p in padroes:
        negado = p.startswith("!")
        if casa_padrao(p[1:] if negado else p, abs_path, rel):
            resultado = None if negado else p
    return resultado

# ------------------------------------------------------------- detecção


def detectores_ativos(cfg):
    ativos = []
    for nome, opc in cfg["detectores"].items():
        if opc.get("ativo", True):
            for rx, val in REGEX_EMBUTIDOS[nome]:
                ativos.append((nome, re.compile(rx), val, int(opc.get("minimo", 1))))
    for p in cfg["padroes_personalizados"]:
        val = VALIDADORES.get(p.get("validar"))
        ativos.append((p["nome"], re.compile(p["regex"]), val, int(p.get("minimo", 1))))
    return ativos


def achados(texto, cfg, incluir_pessoais=True):
    permitidos = set(so_digitos(v) or v for v in cfg["valores_permitidos"]) | set(cfg["valores_permitidos"])
    por_nome = {}
    for nome, rx, val, minimo in detectores_ativos(cfg):
        if not incluir_pessoais and nome in DADOS_PESSOAIS:
            continue
        for m in rx.finditer(texto):
            v = m.group(0)
            if v in permitidos or (so_digitos(v) and so_digitos(v) in permitidos):
                continue
            if val and not val(v):
                continue
            por_nome.setdefault(nome, [minimo, set(), []])
            por_nome[nome][1].add(v)
            por_nome[nome][2].append(m.span())
    return por_nome


def resumo_bloqueio(por_nome):
    motivos = []
    for nome, (minimo, valores, _) in sorted(por_nome.items()):
        if len(valores) >= minimo:
            motivos.append("%s (%d)" % (nome, len(valores)))
    return motivos


def mascarar(texto, cfg):
    por_nome = achados(texto, cfg)
    trechos = []
    for nome, (_, _, spans) in por_nome.items():
        for a, b in spans:
            trechos.append((a, b, nome))
    if not trechos:
        return texto, []
    trechos.sort()
    out, fim, nomes = [], 0, set()
    for a, b, nome in trechos:
        if a < fim:
            continue
        out.append(texto[fim:a])
        out.append("[%s removido pelo guard]" % nome.upper())
        fim = b
        nomes.add(nome)
    out.append(texto[fim:])
    return "".join(out), sorted(nomes)


def ler_texto(caminho):
    try:
        if os.path.getsize(caminho) > LIMITE_BYTES:
            return None
        with open(caminho, "rb") as f:
            bruto = f.read()
    except OSError:
        return None
    if b"\x00" in bruto[:8192]:
        return None
    return bruto.decode("utf-8", errors="replace")

# --------------------------------------------------------------- decisões

AVISO = ("Não tente ler esse conteúdo por outro caminho (terminal, outro comando, cópia, script). "
         "Se ele for necessário para a tarefa, pare e peça ao dev, em '## Para o dev', "
         "uma versão sem dados reais ou uma mudança no .semana/guards.json.")


def checar_leitura(caminho, cfg, raiz, conteudo=None):
    if not caminho:
        return None
    p = casa_lista(cfg["arquivos_protegidos"], caminho, raiz)
    if p:
        return "o arquivo %s é protegido pelo guard (regra '%s')." % (caminho, p)
    alvo = os.path.realpath(os.path.expanduser(caminho))
    if conteudo is None:
        if not os.path.isfile(alvo):
            return None
        conteudo = ler_texto(alvo)
        if conteudo is None:
            return None
    pessoais = casa_lista(cfg["ignorar_dados_em"], caminho, raiz) is None
    motivos = resumo_bloqueio(achados(conteudo, cfg, incluir_pessoais=pessoais))
    if motivos:
        return "o arquivo %s contém dados sensíveis: %s." % (caminho, ", ".join(motivos))
    return None


def checar_escrita(caminho, cfg, raiz):
    if not caminho:
        return None
    p = casa_lista(cfg["arquivos_protegidos"], caminho, raiz)
    if p:
        return "o arquivo %s é protegido pelo guard (regra '%s')." % (caminho, p)
    p = casa_lista(cfg["arquivos_somente_leitura"], caminho, raiz)
    if p:
        return ("o arquivo %s faz parte da configuração de segurança e só o dev pode alterá-lo "
                "(regra '%s')." % (caminho, p))
    return None


SEPARADORES = {";", "|", "||", "&&", "&", "(", ")", "\n"}
LEITURA_PURA = {"cat", "head", "tail", "less", "more", "grep", "rg", "jq", "ls", "wc", "diff", "stat", "file"}
GIT_LEITURA = {"diff", "log", "show", "status", "blame"}


def tokens_do_comando(cmd):
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|()<>")
        lex.whitespace_split = True
        return list(lex)
    except ValueError:
        return cmd.split()


def candidatos(cmd, toks, cwd):
    brutos = set(t for t in toks if t not in SEPARADORES)
    for t in list(brutos):
        if "=" in t:
            brutos.add(t.split("=", 1)[1])
    brutos.update(re.findall(r"[~\w./*?\[\]-]+", cmd))
    out = set()
    for t in brutos:
        t = t.strip("'\"")
        if not t or not re.search(r"[./~]", t):
            continue
        base = os.path.join(cwd, os.path.expanduser(t)) if not os.path.isabs(os.path.expanduser(t)) else os.path.expanduser(t)
        if re.search(r"[*?\[]", t):
            out.update(globmod.glob(base, recursive=True)[:200])
        out.add(base)
        if len(out) > 1000:
            break
    return out


def segmentos(toks):
    atual = []
    for t in toks:
        if t in SEPARADORES:
            if atual:
                yield atual
            atual = []
        else:
            atual.append(t)
    if atual:
        yield atual


def so_leitura(toks, cmd):
    if ">" in toks or re.search(r"\bsed\s+-i|\btee\b", cmd):
        return False
    for seg in segmentos(toks):
        prog = os.path.basename(seg[0])
        if prog in LEITURA_PURA:
            continue
        if prog == "git" and len(seg) > 1 and seg[1] in GIT_LEITURA:
            continue
        if prog.startswith("python") and any(s.endswith("guard.py") for s in seg) and \
                any(a in seg for a in ("--verificar-config", "--testar", "--testar-comando", "--mostrar-config")):
            continue
        return False
    return True


def checar_comando(cmd, cfg, raiz, cwd=None):
    if not cmd:
        return None
    cwd = os.path.realpath(cwd or raiz)
    for rx in cfg["comandos_bloqueados"]:
        if re.search(rx, cmd):
            return "o comando bate com uma regra de comandos bloqueados ('%s')." % rx
    toks = tokens_do_comando(cmd)
    cands = candidatos(cmd, toks, cwd)
    for c in sorted(cands):
        p = casa_lista(cfg["arquivos_protegidos"], c, raiz)
        if p:
            return "o comando usa um arquivo protegido (%s, regra '%s')." % (os.path.relpath(c, cwd) if c.startswith(cwd) else c, p)
    if not so_leitura(toks, cmd):
        for c in sorted(cands):
            p = casa_lista(cfg["arquivos_somente_leitura"], c, raiz)
            if p:
                return ("o comando pode alterar a configuração de segurança (%s, regra '%s'). "
                        "Só o dev pode mudar esses arquivos." % (c, p))
    return None

# ------------------------------------------------------------------ log


def registrar(ferramenta, evento, motivo):
    try:
        base = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
        pasta = os.path.join(base, "semana-guards")
        os.makedirs(pasta, exist_ok=True)
        with open(os.path.join(pasta, "bloqueios.log"), "a", encoding="utf-8") as f:
            f.write("%s\t%s\t%s\t%s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), ferramenta, evento, motivo))
    except OSError:
        pass

# --------------------------------------------------------------- Claude


def claude(entrada, cfg, raiz):
    evento = entrada.get("hook_event_name", "")
    tool = entrada.get("tool_name", "")
    ti = entrada.get("tool_input") or {}
    if evento == "PreToolUse":
        motivo = None
        if tool == "Read":
            motivo = checar_leitura(ti.get("file_path"), cfg, raiz)
        elif tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
            motivo = checar_escrita(ti.get("file_path") or ti.get("notebook_path"), cfg, raiz)
        elif tool == "Grep":
            for chave in ("path", "glob"):
                if ti.get(chave):
                    alvo = ti[chave] if chave == "path" else os.path.join(ti.get("path") or raiz, ti[chave])
                    for c in [alvo] + globmod.glob(alvo, recursive=True)[:200]:
                        motivo = motivo or (casa_lista(cfg["arquivos_protegidos"], c, raiz) and
                                            "a busca inclui um arquivo protegido (%s)." % c)
        elif tool == "Bash":
            motivo = checar_comando(ti.get("command"), cfg, raiz, entrada.get("cwd"))
        if motivo:
            registrar("claude", tool, motivo)
            return {"hookSpecificOutput": {
                "hookEventName": "PreToolUse", "permissionDecision": "deny",
                "permissionDecisionReason": "Bloqueado pelo guard da semana: %s %s" % (motivo, AVISO)}}
        return None
    if evento == "PostToolUse":
        resp = entrada.get("tool_response")
        removidos = []
        if tool == "Bash" and isinstance(resp, dict):
            novo = dict(resp)
            for k in ("stdout", "stderr"):
                if isinstance(resp.get(k), str):
                    novo[k], r = mascarar(resp[k], cfg)
                    removidos += r
        elif tool.startswith("mcp__") and isinstance(resp, str):
            novo, removidos = mascarar(resp, cfg)
        elif tool.startswith("mcp__") and isinstance(resp, list):
            novo = []
            for bloco in resp:
                if isinstance(bloco, dict) and isinstance(bloco.get("text"), str):
                    bloco = dict(bloco)
                    bloco["text"], r = mascarar(bloco["text"], cfg)
                    removidos += r
                novo.append(bloco)
        else:
            return None
        if not removidos:
            return None
        registrar("claude", tool + " (saída)", "mascarado: " + ", ".join(sorted(set(removidos))))
        return {"hookSpecificOutput": {
            "hookEventName": "PostToolUse", "updatedToolOutput": novo,
            "additionalContext": ("O guard da semana mascarou dados sensíveis nesta saída (%s). "
                                  "Não tente obter os valores originais. %s") % (", ".join(sorted(set(removidos))), AVISO)}}
    return None

# --------------------------------------------------------------- Cursor


def caminhos_em(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, str) and re.search(r"path|file|target", k, re.I):
                yield v
            elif isinstance(v, (dict, list)):
                for c in caminhos_em(v):
                    yield c
    elif isinstance(obj, list):
        for v in obj:
            for c in caminhos_em(v):
                yield c


def cursor(entrada, cfg, raiz):
    evento = entrada.get("hook_event_name", "")
    if evento == "beforeReadFile":
        motivo = checar_leitura(entrada.get("file_path"), cfg, raiz, entrada.get("content"))
        if motivo:
            registrar("cursor", evento, motivo)
            return {"permission": "deny", "user_message": "Guard da semana: " + motivo}
        return {"permission": "allow"}
    if evento == "beforeShellExecution":
        motivo = checar_comando(entrada.get("command"), cfg, raiz, entrada.get("cwd"))
        if motivo:
            registrar("cursor", evento, motivo)
            return {"permission": "deny", "user_message": "Guard da semana: " + motivo,
                    "agent_message": "Bloqueado pelo guard da semana: %s %s" % (motivo, AVISO)}
        return {"permission": "allow"}
    if evento == "preToolUse":
        tool = entrada.get("tool_name", "")
        ti = entrada.get("tool_input") or {}
        motivo = None
        for c in caminhos_em(ti):
            if tool == "Grep":
                motivo = casa_lista(cfg["arquivos_protegidos"], c, raiz) and "a busca inclui um arquivo protegido (%s)." % c
            elif tool == "Read":
                motivo = checar_leitura(c, cfg, raiz)
            else:
                motivo = checar_escrita(c, cfg, raiz)
            if motivo:
                break
        if tool == "Shell" and not motivo:
            motivo = checar_comando(ti.get("command"), cfg, raiz, ti.get("working_directory") or entrada.get("cwd"))
        if motivo:
            registrar("cursor", tool, motivo)
            return {"permission": "deny", "user_message": "Guard da semana: " + motivo,
                    "agent_message": "Bloqueado pelo guard da semana: %s %s" % (motivo, AVISO)}
        return {"permission": "allow"}
    return None

# ------------------------------------------------------------------ main


def modo_hook(ferramenta):
    bruto = sys.stdin.read()
    try:
        entrada = json.loads(bruto) if bruto.strip() else {}
    except ValueError:
        entrada = {}
    raiz = raiz_do_projeto(entrada)
    try:
        cfg, _ = carregar_config(raiz)
    except ErroConfig as e:
        # configuração quebrada: bloqueia, porque o dev espera estar protegido
        msg = "guards.json inválido, corrija antes de continuar: %s" % e
        sys.stderr.write("Guard da semana: " + msg + "\n")
        sys.exit(2)
    try:
        saida = claude(entrada, cfg, raiz) if ferramenta == "claude" else cursor(entrada, cfg, raiz)
    except Exception as e:  # erro interno: não trava o trabalho, mas avisa
        sys.stderr.write("Guard da semana: erro interno (%s). A ação seguiu sem verificação.\n" % e)
        registrar(ferramenta, "erro", repr(e))
        if ferramenta == "cursor":
            print(json.dumps({"permission": "allow"}))
        sys.exit(0)
    if saida is not None:
        print(json.dumps(saida, ensure_ascii=False))
    sys.exit(0)


def main(argv):
    if "--ferramenta" in argv:
        modo_hook(argv[argv.index("--ferramenta") + 1])
        return
    raiz = raiz_do_projeto()
    if argv[:1] == ["--verificar-config"] and len(argv) == 2:
        try:
            dados = ler_json(argv[1])
            validar_config(dados, argv[1])
        except (ErroConfig, OSError) as e:
            print("ERRO: %s" % e)
            sys.exit(1)
        cfg = juntar(PADROES, dados)
        print("OK: %s é válido. Detectores ativos: %s" % (argv[1], ", ".join(
            n for n, o in cfg["detectores"].items() if o.get("ativo", True))))
        return
    try:
        cfg, fontes = carregar_config(raiz)
    except ErroConfig as e:
        print("ERRO: %s" % e)
        sys.exit(1)
    if argv[:1] == ["--mostrar-config"]:
        print("Pasta raiz: %s\nFontes: %s" % (raiz, ", ".join(fontes) or "só os padrões embutidos"))
        print(json.dumps(cfg, ensure_ascii=False, indent=2))
        return
    if argv[:1] == ["--testar"] and len(argv) > 1:
        for arq in argv[1:]:
            motivo = checar_leitura(arq, cfg, raiz)
            print("%s: %s" % (arq, "BLOQUEADO, " + motivo if motivo else "liberado"))
        return
    if argv[:1] == ["--testar-comando"] and len(argv) == 2:
        motivo = checar_comando(argv[1], cfg, raiz, os.getcwd())
        print("BLOQUEADO, " + motivo if motivo else "liberado")
        return
    print(__doc__)
    sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
