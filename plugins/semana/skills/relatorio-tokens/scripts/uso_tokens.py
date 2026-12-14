#!/usr/bin/env python3
"""Consumo de tokens por agente e por issue (Claude Code): registro e relatório.

Registro (hook, nunca bloqueia):
  python3 uso_tokens.py --hook
  Roda no SubagentStop (cada vez que um subagente termina, inclusive depois de uma
  retomada) e no Stop (fim de cada resposta da conversa principal, o coordenador).
  Soma o "usage" do histórico do agente e grava um retrato em
  ~/.local/state/semana/uso-tokens.jsonl. Só números: nenhum texto da conversa.

Relatório (só dados, sem recomendação):
  python3 uso_tokens.py --relatorio [--desde AAAA-MM-DD] [--saida ARQUIVO] [--todos-os-projetos]

Só biblioteca padrão do Python 3.8+.
"""
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict

CAMPOS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
NOMES = {"input_tokens": "Entrada", "cache_creation_input_tokens": "Cache (escrita)",
         "cache_read_input_tokens": "Cache (leitura)", "output_tokens": "Saída"}
RX_ISSUE = re.compile(r"docs/(planejamento/[\w.-]+|\d{3,}-[a-z0-9-]+)/")


def pasta_estado():
    base = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
    return os.path.join(base, "semana")


def arquivo_registro():
    return os.path.join(pasta_estado(), "uso-tokens.jsonl")

# ---------------------------------------------------------------- leitura


def somar_transcript(caminho, ignorar_sidechain):
    """Soma o usage das mensagens do modelo, sem contar duas vezes a mesma
    mensagem (o histórico pode gravar uma resposta em várias linhas)."""
    total = Counter()
    por_modelo = defaultdict(Counter)
    vistos = set()
    issues = Counter()
    mensagens = 0
    with open(os.path.expanduser(caminho), encoding="utf-8", errors="replace") as f:
        for linha in f:
            for m in RX_ISSUE.finditer(linha):
                issues[m.group(1)] += 1
            if '"usage"' not in linha:
                continue
            try:
                d = json.loads(linha)
            except ValueError:
                continue
            if ignorar_sidechain and d.get("isSidechain"):
                continue
            msg = d.get("message") or {}
            uso = msg.get("usage")
            if d.get("type") != "assistant" or not isinstance(uso, dict):
                continue
            chave = (msg.get("id"), d.get("requestId"))
            if chave != (None, None):
                if chave in vistos:
                    continue
                vistos.add(chave)
            mensagens += 1
            modelo = msg.get("model") or "?"
            for c in CAMPOS:
                v = uso.get(c) or 0
                if isinstance(v, int):
                    total[c] += v
                    por_modelo[modelo][c] += v
    issue = issues.most_common(1)[0][0] if issues else None
    return total, por_modelo, issue, mensagens


def issue_da_branch(pasta):
    try:
        import subprocess
        r = subprocess.run(["git", "-C", pasta, "symbolic-ref", "--short", "-q", "HEAD"],
                           capture_output=True, text=True, timeout=3)
        b = r.stdout.strip()
        return b if re.match(r"^\d{3,}-", b) else None
    except Exception:
        return None


def raiz(entrada):
    return os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR") or entrada.get("cwd") or os.getcwd())


def modo_hook():
    try:
        bruto = sys.stdin.read()
        entrada = json.loads(bruto) if bruto.strip() else {}
        evento = entrada.get("hook_event_name")
        if evento == "SubagentStop" and entrada.get("agent_transcript_path"):
            caminho = entrada["agent_transcript_path"]
            agente = (entrada.get("agent_type") or "subagente").split(":")[-1]
            chave = "agente:" + str(entrada.get("agent_id") or caminho)
            sidechain = False
        elif evento == "Stop" and entrada.get("transcript_path"):
            caminho = entrada["transcript_path"]
            agente = "coordenador"
            chave = "sessao:" + str(entrada.get("session_id") or caminho)
            sidechain = True
        else:
            sys.exit(0)
        total, por_modelo, issue, mensagens = somar_transcript(caminho, sidechain)
        if not mensagens:
            sys.exit(0)
        linha = {
            "data": time.strftime("%Y-%m-%dT%H:%M:%S"), "projeto": raiz(entrada),
            "sessao": entrada.get("session_id"), "chave": chave, "agente": agente,
            "issue": issue or issue_da_branch(entrada.get("cwd") or raiz(entrada)),
            "mensagens": mensagens, "tokens": dict(total),
            "por_modelo": {m: dict(c) for m, c in por_modelo.items()},
        }
        os.makedirs(pasta_estado(), exist_ok=True)
        with open(arquivo_registro(), "a", encoding="utf-8") as f:
            f.write(json.dumps(linha, ensure_ascii=False) + "\n")
    except SystemExit:
        raise
    except Exception as e:  # o registro nunca atrapalha o trabalho
        sys.stderr.write("uso_tokens: registro ignorado (%s)\n" % e)
    sys.exit(0)

# --------------------------------------------------------------- relatório


def ler_retratos(projeto, desde, todos):
    """Último retrato de cada agente (cada retomada regrava o total acumulado)."""
    ultimos = {}
    try:
        with open(arquivo_registro(), encoding="utf-8") as f:
            for l in f:
                try:
                    d = json.loads(l)
                except ValueError:
                    continue
                if not todos and d.get("projeto") != projeto:
                    continue
                ultimos[d["chave"]] = d
    except OSError:
        pass
    vals = list(ultimos.values())
    if desde:
        vals = [d for d in vals if d.get("data", "") >= desde]
    return vals


def total(d):
    return sum(d.get(c, 0) for c in CAMPOS)


def fmt(n):
    return "{:,}".format(n).replace(",", ".")


def somar(itens):
    t = Counter()
    for d in itens:
        for c in CAMPOS:
            t[c] += d["tokens"].get(c, 0)
    return t


def tabela(linhas, primeira):
    L = ["| %s | Instâncias | %s | Total |" % (primeira, " | ".join(NOMES[c] for c in CAMPOS)),
         "| --- | --- | %s | --- |" % " | ".join("---" for _ in CAMPOS)]
    for rotulo, itens in linhas:
        t = somar(itens)
        L.append("| %s | %d | %s | %s |" % (rotulo, len(itens), " | ".join(fmt(t[c]) for c in CAMPOS), fmt(total(t))))
    return L


def relatorio(projeto, desde, todos):
    dados = ler_retratos(projeto, desde, todos)
    L = ["# Consumo de tokens por agente e por issue", ""]
    L.append("Gerado em %s · projeto: `%s`%s." % (time.strftime("%Y-%m-%d %H:%M"), "todos" if todos else projeto,
                                               (" · desde %s" % desde) if desde else ""))
    L.append("")
    L.append("Este relatório só reúne dados para o dev analisar. Ele não recomenda modelo nem mudança.")
    L.append("")
    L.append("**Como ler:** *Entrada* é o texto novo enviado ao modelo; *Cache (escrita)* é o texto que passou a ficar "
             "em cache; *Cache (leitura)* é o texto reaproveitado do cache (bem mais barato, mas conta no limite de uso); "
             "*Saída* é o que o modelo escreveu, incluindo o raciocínio. *Instâncias* é quantas execuções de agente "
             "entraram na soma (uma retomada conta na mesma instância). O coordenador é a conversa principal.")
    L.append("")
    if not dados:
        L.append("Nenhum registro no período. O registro começa quando o plugin está instalado e um agente termina uma tarefa.")
        return "\n".join(L) + "\n"

    geral = somar(dados)
    L.append("**Total no período:** %s tokens em %d instâncias." % (fmt(total(geral)), len(dados)))
    L.append("")

    L.append("## Por agente")
    L.append("")
    por_ag = defaultdict(list)
    for d in dados:
        por_ag[d["agente"]].append(d)
    ordem = sorted(por_ag, key=lambda a: -total(somar(por_ag[a])))
    L += tabela([(a, por_ag[a]) for a in ordem], "Agente")
    L.append("")
    L.append("Parte de cada agente no total: " + " · ".join(
        "%s %d%%" % (a, round(100.0 * total(somar(por_ag[a])) / max(total(geral), 1))) for a in ordem))
    L.append("")

    L.append("## Por issue e agente")
    L.append("")
    por_issue = defaultdict(lambda: defaultdict(list))
    for d in dados:
        por_issue[d.get("issue") or "(sem issue identificada)"][d["agente"]].append(d)
    for iss in sorted(por_issue):
        grupo = por_issue[iss]
        todos_itens = [x for v in grupo.values() for x in v]
        L.append("### %s — %s tokens" % (iss, fmt(total(somar(todos_itens)))))
        L.append("")
        L += tabela([(a, grupo[a]) for a in sorted(grupo, key=lambda a: -total(somar(grupo[a])))], "Agente")
        L.append("")

    L.append("## Por modelo")
    L.append("")
    por_mod = defaultdict(Counter)
    for d in dados:
        for m, c in d.get("por_modelo", {}).items():
            for k in CAMPOS:
                por_mod[m][k] += c.get(k, 0)
    L.append("| Modelo | %s | Total |" % " | ".join(NOMES[c] for c in CAMPOS))
    L.append("| --- | %s | --- |" % " | ".join("---" for _ in CAMPOS))
    for m in sorted(por_mod, key=lambda m: -total(por_mod[m])):
        L.append("| %s | %s | %s |" % (m, " | ".join(fmt(por_mod[m][c]) for c in CAMPOS), fmt(total(por_mod[m]))))
    L.append("")
    L.append("A issue de cada agente vem das pastas `docs/<issue>/` que ele usou (ou da branch). Fonte: `%s`." % arquivo_registro())
    return "\n".join(L) + "\n"


def main(argv):
    if argv[:1] == ["--hook"]:
        modo_hook()
        return
    if argv[:1] == ["--relatorio"]:
        desde = argv[argv.index("--desde") + 1] if "--desde" in argv else None
        todos = "--todos-os-projetos" in argv
        projeto = os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
        saida = argv[argv.index("--saida") + 1] if "--saida" in argv else os.path.join(projeto, ".semana", "relatorio-tokens.md")
        texto = relatorio(projeto, desde, todos)
        os.makedirs(os.path.dirname(saida), exist_ok=True)
        with open(saida, "w", encoding="utf-8") as f:
            f.write(texto)
        print("Relatório em %s" % saida)
        return
    print(__doc__)
    sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
