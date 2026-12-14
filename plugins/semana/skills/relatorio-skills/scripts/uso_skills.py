#!/usr/bin/env python3
"""Uso de skills pelos agentes da semana: registro e relatório.

Registro (hook, nunca bloqueia):
  python3 uso_skills.py --hook claude   PreToolUse de Skill e Read (plugin do Claude Code)
  python3 uso_skills.py --hook cursor   beforeReadFile (Cursor)
  Cada uso vira uma linha em ~/.local/state/semana/uso-skills.jsonl:
  data, projeto, issue (pela branch), agente, skill, como (chamada | leitura | referência).

Relatório (só dados, sem recomendação):
  python3 uso_skills.py --relatorio [--desde AAAA-MM-DD] [--saida ARQUIVO] [--todos-os-projetos]
  Junta o registro do hook, as declarações dos agentes (docs/*/skills-usadas.md)
  e o inventário de agentes e skills instalados.

Só biblioteca padrão do Python 3.8+.
"""
import glob
import json
import os
import re
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.normpath(os.path.join(AQUI, "..", "..", ".."))  # plugins/semana (ou a cópia instalada)


def pasta_estado():
    base = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
    return os.path.join(base, "semana")


def arquivo_registro():
    return os.path.join(pasta_estado(), "uso-skills.jsonl")

# ------------------------------------------------------------------ hook


def raiz_do_projeto(entrada):
    for var in ("CLAUDE_PROJECT_DIR", "CURSOR_PROJECT_DIR"):
        if os.environ.get(var):
            return os.path.realpath(os.environ[var])
    raizes = entrada.get("workspace_roots") or []
    if raizes:
        return os.path.realpath(raizes[0])
    return os.path.realpath(entrada.get("cwd") or os.getcwd())


def issue_da_branch(pasta):
    try:
        r = subprocess.run(["git", "-C", pasta, "symbolic-ref", "--short", "-q", "HEAD"],
                           capture_output=True, text=True, timeout=3)
    except (OSError, subprocess.SubprocessError):
        return None
    branch = r.stdout.strip()
    return branch if re.match(r"^\d{3,}-", branch) else None


def skill_do_caminho(caminho):
    """.../skills/<nome>/SKILL.md -> (nome, 'leitura'); .../skills/<nome>/<outro arquivo> -> (nome, 'referência')."""
    if not caminho:
        return None, None
    partes = os.path.normpath(caminho).split(os.sep)
    for i in range(len(partes) - 3, -1, -1):
        if partes[i] == "skills":
            resto = partes[i + 1:]
            pasta_skill = os.sep.join(partes[:i + 2])
            if not os.path.isfile(os.path.join(pasta_skill, "SKILL.md")):
                return None, None  # uma pasta "skills" do código do projeto, não uma skill
            como = "leitura" if resto == [resto[0], "SKILL.md"] else "referência"
            return resto[0], como
    return None, None


def evento(entrada, ferramenta):
    tool = entrada.get("tool_name", "")
    ti = entrada.get("tool_input") or {}
    if ferramenta == "claude" and tool == "Skill":
        nome = ti.get("skill") or ti.get("name") or ti.get("command") or ""
        return nome.split(":")[-1].lstrip("/").strip() or None, "chamada"
    if ferramenta == "claude" and tool == "Read":
        return skill_do_caminho(ti.get("file_path"))
    if ferramenta == "cursor" and entrada.get("hook_event_name") == "beforeReadFile":
        return skill_do_caminho(entrada.get("file_path"))
    return None, None


def modo_hook(ferramenta):
    try:
        bruto = sys.stdin.read()
        entrada = json.loads(bruto) if bruto.strip() else {}
        skill, como = evento(entrada, ferramenta)
        if skill:
            raiz = raiz_do_projeto(entrada)
            cwd = entrada.get("cwd") or raiz
            agente = (entrada.get("agent_type") or "").split(":")[-1] or "principal"
            linha = {"data": time.strftime("%Y-%m-%dT%H:%M:%S"), "ferramenta": ferramenta, "projeto": raiz,
                     "issue": issue_da_branch(cwd), "agente": agente, "skill": skill, "como": como}
            os.makedirs(pasta_estado(), exist_ok=True)
            with open(arquivo_registro(), "a", encoding="utf-8") as f:
                f.write(json.dumps(linha, ensure_ascii=False) + "\n")
    except Exception as e:  # o registro nunca atrapalha o trabalho
        sys.stderr.write("uso_skills: registro ignorado (%s)\n" % e)
    if ferramenta == "cursor":
        print(json.dumps({"permission": "allow"}))
    sys.exit(0)

# ------------------------------------------------------------ inventário


def frontmatter(texto):
    m = re.match(r"^---\n(.*?)\n---\n", texto, re.S)
    return m.group(1) if m else ""


def palavras(caminho):
    try:
        with open(caminho, encoding="utf-8", errors="replace") as f:
            return len(f.read().split())
    except OSError:
        return 0


def ler_agentes(pastas):
    """Agentes e suas skills pré-carregadas: o campo skills: do Claude Code, ou a frase
    'carrego estas skills pelo nome' que a versão do Cursor usa no lugar."""
    agentes = {}
    for pasta in pastas:
        for arq in sorted(glob.glob(os.path.join(pasta, "*.md"))):
            with open(arq, encoding="utf-8", errors="replace") as f:
                texto = f.read()
            fm = frontmatter(texto)
            nome = re.search(r"^name:\s*(.+)$", fm, re.M)
            if not nome or nome.group(1).strip() in agentes:
                continue
            bloco = re.search(r"^skills:\n((?:[ \t]+-[ \t]+.+\n?)*)", fm + "\n", re.M)
            pre = re.findall(r"-\s+(\S+)", bloco.group(1)) if bloco else []
            citadas = re.search(r"carrego estas skills pelo nome: ([^\n]+?)\. ", texto)
            if citadas:
                pre += re.findall(r"`([a-z0-9-]+)`", citadas.group(1))
            agentes[nome.group(1).strip()] = {"arquivo": arq, "pre": sorted(set(x.split(":")[-1] for x in pre))}
    return agentes


def ler_skills(pastas):
    skills = {}
    for pasta in pastas:
        for arq in sorted(glob.glob(os.path.join(pasta, "*", "SKILL.md"))):
            nome = os.path.basename(os.path.dirname(arq))
            if nome in skills:
                continue
            refs = [p for p in glob.glob(os.path.join(os.path.dirname(arq), "**", "*"), recursive=True)
                    if os.path.isfile(p) and p != arq and p.endswith((".md", ".txt"))]
            skills[nome] = {"pasta": os.path.dirname(arq), "palavras": palavras(arq),
                            "palavras_refs": sum(palavras(p) for p in refs)}
    return skills


def pastas_padrao(raiz):
    agentes = [os.path.join(PLUGIN, "agents"), os.path.expanduser("~/.claude/agents"),
               os.path.join(raiz, ".claude", "agents"), os.path.expanduser("~/.cursor/agents"),
               os.path.join(raiz, ".cursor", "agents")]
    skills = [os.path.join(PLUGIN, "skills"), os.path.expanduser("~/.claude/skills"),
              os.path.join(raiz, ".claude", "skills"), os.path.expanduser("~/.agents/skills"),
              os.path.join(raiz, ".agents", "skills")]
    return [p for p in agentes if os.path.isdir(p)], [p for p in skills if os.path.isdir(p)]

# ------------------------------------------------------------- relatório


def ler_registro(raiz, desde, todos):
    linhas = []
    try:
        with open(arquivo_registro(), encoding="utf-8") as f:
            for l in f:
                try:
                    d = json.loads(l)
                except ValueError:
                    continue
                if not todos and d.get("projeto") != raiz:
                    continue
                if desde and d.get("data", "") < desde:
                    continue
                linhas.append(d)
    except OSError:
        pass
    return linhas


RX_DECL = re.compile(r"^-\s*(\d{4}-\d{2}-\d{2})\s*·\s*([\w-]+)\s*·\s*(.*)$")


def ler_declaracoes(raiz, desde):
    """docs/<pasta>/skills-usadas.md, linhas do tipo:
    - 2026-12-14 · segunda-feira · usadas: spec-funcional (critérios) · sem uso: create-adr"""
    out = []
    for arq in sorted(glob.glob(os.path.join(raiz, "docs", "*", "skills-usadas.md"))):
        issue = os.path.basename(os.path.dirname(arq))
        with open(arq, encoding="utf-8", errors="replace") as f:
            conteudo = f.read().splitlines()
        for l in conteudo:
            m = RX_DECL.match(l.strip())
            if not m or (desde and m.group(1) < desde):
                continue
            data, agente, resto = m.groups()
            partes = {k.strip(): v for k, _, v in (p.partition(":") for p in resto.split("·"))}
            out.append({"data": data, "issue": issue, "agente": agente,
                        "usadas": nomes_de_skill(partes.get("usadas", "")),
                        "sem_uso": nomes_de_skill(partes.get("sem uso", ""))})
    return out


def nomes_de_skill(texto):
    """'spec-funcional (critérios), issue-gitlab' -> ['spec-funcional', 'issue-gitlab'].
    Ignora o que está entre parênteses, 'nenhuma' e 'não informado'."""
    texto = re.sub(r"\([^)]*\)", "", texto)
    nomes = []
    for item in texto.split(","):
        item = item.strip()
        if not item or item.startswith(("nenhum", "não informado")):
            continue
        m = re.match(r"`?([a-z0-9][a-z0-9-]*)`?(\s|$)", item)
        if m:
            nomes.append(m.group(1))
    return nomes


def tokens(p):
    return int(p * 1.6)


def relatorio(raiz, desde, todos):
    pastas_ag, pastas_sk = pastas_padrao(raiz)
    agentes = ler_agentes(pastas_ag)
    skills = ler_skills(pastas_sk)
    reg = ler_registro(raiz, desde, todos)
    decl = ler_declaracoes(raiz, desde)

    issues = sorted({d["issue"] for d in reg if d.get("issue")} | {d["issue"] for d in decl})
    L = []
    L.append("# Uso de skills pelos agentes da semana")
    L.append("")
    L.append("Gerado em %s · projeto: `%s`%s%s." % (
        time.strftime("%Y-%m-%d %H:%M"), "todos" if todos else raiz,
        (" · desde %s" % desde) if desde else "", " · issues no período: %d" % len(issues)))
    L.append("")
    L.append("Este relatório só reúne dados para o dev analisar. Ele não recomenda tirar, mover ou manter nenhuma skill.")
    L.append("")
    L.append("**Fontes:** o registro automático (hook a cada chamada de skill ou leitura de arquivo de skill: `%s`), "
             "as declarações dos agentes (`docs/*/skills-usadas.md`) e os arquivos de agentes e skills instalados." % arquivo_registro())
    L.append("")
    L.append("**Tamanho:** palavras do `SKILL.md` (≈ tokens). Uma skill pré-carregada entra inteira no contexto do agente "
             "a cada chamada; uma skill só instalada entra com nome e descrição, e o conteúdo carrega quando é usada.")
    L.append("")

    # por agente
    L.append("## Por agente")
    L.append("")
    nomes_agentes = sorted(set(agentes) | {d["agente"] for d in reg} | {d["agente"] for d in decl})
    for ag in nomes_agentes:
        info = agentes.get(ag, {"pre": [], "arquivo": "—"})
        L.append("### %s" % ag)
        L.append("")
        if info["arquivo"] != "—":
            peso = sum(skills.get(s, {}).get("palavras", 0) for s in info["pre"])
            L.append("Arquivo: `%s` · pré-carregadas: %d (%d palavras, ≈ %d tokens no início de cada chamada)" % (
                info["arquivo"], len(info["pre"]), peso, tokens(peso)))
            L.append("")
        regs = [d for d in reg if d["agente"] == ag]
        decs = [d for d in decl if d["agente"] == ag]
        nomes = sorted(set(info["pre"]) | {d["skill"] for d in regs} |
                       {s for d in decs for s in d["usadas"] + d["sem_uso"]})
        if not nomes:
            L.append("Sem skills pré-carregadas e sem uso registrado no período.")
            L.append("")
            continue
        L.append("| Skill | Pré-carregada | Palavras (+ referências) | Chamadas | Leituras | Referências | Declarada usada | Declarada sem uso | Issues | Último uso |")
        L.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
        for s in nomes:
            r = [d for d in regs if d["skill"] == s]
            du = [d for d in decs if s in d["usadas"]]
            ds = [d for d in decs if s in d["sem_uso"]]
            iss = sorted({d.get("issue") for d in r if d.get("issue")} | {d["issue"] for d in du})
            datas = [d["data"][:10] for d in r] + [d["data"] for d in du]
            sk = skills.get(s, {})
            L.append("| %s | %s | %s | %d | %d | %d | %d | %d | %s | %s |" % (
                s, "sim" if s in info["pre"] else "não",
                ("%d (+%d)" % (sk["palavras"], sk["palavras_refs"])) if sk else "não encontrada",
                sum(1 for d in r if d["como"] == "chamada"), sum(1 for d in r if d["como"] == "leitura"),
                sum(1 for d in r if d["como"] == "referência"), len(du), len(ds),
                ", ".join(iss) or "—", max(datas) if datas else "—"))
        L.append("")

    # inventário
    L.append("## Todas as skills instaladas")
    L.append("")
    L.append("| Skill | Pasta | Palavras | Palavras nas referências | Pré-carregada por | Usos registrados no período |")
    L.append("| --- | --- | --- | --- | --- | --- |")
    for s, sk in sorted(skills.items()):
        por = [a for a, i in agentes.items() if s in i["pre"]]
        usos = sum(1 for d in reg if d["skill"] == s) + sum(1 for d in decl if s in d["usadas"])
        L.append("| %s | `%s` | %d | %d | %s | %d |" % (s, sk["pasta"], sk["palavras"], sk["palavras_refs"],
                                                       ", ".join(sorted(por)) or "—", usos))
    L.append("")

    # por issue
    L.append("## Por issue")
    L.append("")
    if not issues:
        L.append("Nenhuma issue no período.")
    for iss in issues:
        r = [d for d in reg if d.get("issue") == iss]
        dd = [d for d in decl if d["issue"] == iss]
        por_ag = {}
        for d in r:
            por_ag.setdefault(d["agente"], set()).add(d["skill"])
        for d in dd:
            por_ag.setdefault(d["agente"], set()).update(d["usadas"])
        L.append("- **%s:** %s" % (iss, "; ".join("%s → %s" % (a, ", ".join(sorted(v))) for a, v in sorted(por_ag.items())) or "—"))
    L.append("")
    L.append("Pastas lidas — agentes: %s · skills: %s" % (", ".join("`%s`" % p for p in pastas_ag) or "nenhuma",
                                                           ", ".join("`%s`" % p for p in pastas_sk) or "nenhuma"))
    return "\n".join(L) + "\n"


def main(argv):
    if argv[:1] == ["--hook"] and len(argv) == 2:
        modo_hook(argv[1])
        return
    if argv[:1] == ["--relatorio"]:
        desde = argv[argv.index("--desde") + 1] if "--desde" in argv else None
        todos = "--todos-os-projetos" in argv
        raiz = os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("CURSOR_PROJECT_DIR") or os.getcwd())
        saida = argv[argv.index("--saida") + 1] if "--saida" in argv else os.path.join(raiz, ".semana", "relatorio-skills.md")
        texto = relatorio(raiz, desde, todos)
        os.makedirs(os.path.dirname(saida), exist_ok=True)
        with open(saida, "w", encoding="utf-8") as f:
            f.write(texto)
        print("Relatório em %s" % saida)
        return
    print(__doc__)
    sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
