#!/usr/bin/env python3
"""Gera a versão Cursor (Grok Build) a partir do plugin do Claude Code.

Fonte única: plugins/semana/  (agents/ e skills/)
Saída:       cursor/agents/   e  cursor/skills/semana/  (o coordenador)

As demais skills não são copiadas para o repositório: o cursor/instalar.sh
copia direto de plugins/semana/skills/ na hora de instalar.

Uso:  python3 tools/gerar_cursor.py   (rode na raiz do repositório)
"""
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_AGENTS = ROOT / "plugins/semana/agents"
SRC_COORD = ROOT / "plugins/semana/skills/iniciar/SKILL.md"
OUT = ROOT / "cursor"
OUT_AGENTS = OUT / "agents"
OUT_COORD = OUT / "skills/semana/SKILL.md"

SKILLS_DIR = "~/.agents/skills"


def split_frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        raise SystemExit("arquivo sem frontmatter")
    return m.group(1), m.group(2)


def field(fm, name):
    m = re.search(rf"^{name}:\s*(.+)$", fm, re.M)
    return m.group(1).strip() if m else None


def skills_list(fm):
    m = re.search(r"^skills:\n((?:  - .+\n?)+)", fm, re.M)
    if not m:
        return []
    return [l.strip()[2:].replace("semana:", "") for l in m.group(1).splitlines() if l.strip()]


def common_body_fixes(body):
    body = body.replace("${CLAUDE_PLUGIN_ROOT}/skills/", f"{SKILLS_DIR}/")
    body = body.replace("(skill `semana:iniciar`)", "(skill `semana`)")
    body = body.replace("/semana:", "/")
    body = body.replace("`semana:explorador`", "`explorador`")
    body = re.sub(r"`semana:([a-z0-9-]+)`", r"`\1`", body)
    body = body.replace("subagente do Claude Code", "subagente")
    # a nota de nomes do plugin não vale no Cursor
    body = re.sub(r"- \*\*Nomes no plugin:\*\*.*\n", "", body)
    return body


def gerar_agents():
    if OUT_AGENTS.exists():
        shutil.rmtree(OUT_AGENTS)
    OUT_AGENTS.mkdir(parents=True)
    for src in sorted(SRC_AGENTS.glob("*.md")):
        fm, body = split_frontmatter(src.read_text(encoding="utf-8"))
        name = field(fm, "name")
        desc = field(fm, "description")
        model = field(fm, "model")
        effort = field(fm, "effort")
        if effort:
            model = f"{model}[effort={effort}]"
        skills = skills_list(fm)
        body = common_body_fixes(body)
        if skills:
            lista = ", ".join(f"`{s}`" for s in skills)
            aviso = (
                "\n## Skills que eu uso sempre\n\n"
                f"No começo de cada chamada, carrego estas skills pelo nome: {lista}. "
                f"Elas ficam em `{SKILLS_DIR}/`. Se alguma não aparecer, leio o `SKILL.md` dela direto nessa pasta.\n"
            )
            # logo depois do título e do primeiro parágrafo
            partes = body.split("\n\n", 2)
            body = partes[0] + "\n\n" + partes[1] + "\n" + aviso + "\n" + (partes[2] if len(partes) > 2 else "")
        out = f"---\nname: {name}\ndescription: {desc}\nmodel: {model}\n---\n{body}"
        (OUT_AGENTS / src.name).write_text(out, encoding="utf-8")
        print("agente:", src.name, "->", model)


def gerar_coordenador():
    fm, body = split_frontmatter(SRC_COORD.read_text(encoding="utf-8"))
    desc = field(fm, "description").replace('"/semana:iniciar"', '"/semana"')
    body = body.replace("/semana:iniciar", "/semana")
    body = body.replace(
        "- Use a ferramenta de agentes com o nome do subagente do plugin: `semana:segunda-feira`, `semana:terca-feira`, `semana:quarta-feira`, `semana:quinta-feira`, `semana:sexta-feira`, `semana:sabado`. Nos passos abaixo eles aparecem sem o prefixo, para facilitar a leitura.",
        "- Chame o subagente pelo nome: `segunda-feira`, `terca-feira`, `quarta-feira`, `quinta-feira`, `sexta-feira`, `sabado`.",
    )
    body = body.replace(
        "- **Guarde o ID de cada subagente.** Para continuar o trabalho do mesmo subagente (respostas do dev, correções), retome-o com `SendMessage` usando esse ID, para ele manter o histórico. Só abra uma instância nova quando a etapa mudar, ou quando um pacote novo começar.",
        "- **Guarde o ID de cada subagente** (cada execução devolve um ID de agente). Para continuar o trabalho do mesmo subagente (respostas do dev, correções), retome-o passando esse ID, para ele manter o histórico. Só abra uma instância nova quando a etapa mudar, ou quando um pacote novo começar.\n- Se a retomada por ID não funcionar, abra uma instância nova e passe junto: o que ela devolveu antes, a resposta do dev e os caminhos dos arquivos da pasta da issue. Os arquivos são a memória do fluxo.",
    )
    body = common_body_fixes(body)
    OUT_COORD.parent.mkdir(parents=True, exist_ok=True)
    OUT_COORD.write_text(f"---\nname: semana\ndescription: {desc}\n---\n{body}", encoding="utf-8")
    print("coordenador: cursor/skills/semana/SKILL.md")


if __name__ == "__main__":
    gerar_agents()
    gerar_coordenador()
