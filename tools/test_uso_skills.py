#!/usr/bin/env python3
"""Testes do registro e do relatório de uso de skills.  Rode na raiz:  python3 tools/test_uso_skills.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugins", "semana",
                      "skills", "relatorio-skills", "scripts", "uso_skills.py")


class TestUsoSkills(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = os.path.join(self.tmp.name, "home")
        self.proj = os.path.join(self.home, "proj")
        os.makedirs(self.proj)
        subprocess.run(["git", "init", "-q", "-b", "042-filtro-por-categoria", self.proj], check=True)
        self.skill = os.path.join(self.home, ".claude", "skills", "minha-skill")
        os.makedirs(os.path.join(self.skill, "references"))
        with open(os.path.join(self.skill, "SKILL.md"), "w") as f:
            f.write("---\nname: minha-skill\ndescription: teste\n---\n" + "palavra " * 100)
        with open(os.path.join(self.skill, "references", "extra.md"), "w") as f:
            f.write("ref " * 50)
        os.makedirs(os.path.join(self.proj, "src", "skills", "dominio"))

    def tearDown(self):
        self.tmp.cleanup()

    def env(self):
        e = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "CURSOR_PROJECT_DIR")}
        e.update({"HOME": self.home, "CLAUDE_PROJECT_DIR": self.proj, "XDG_STATE_HOME": os.path.join(self.tmp.name, "state")})
        return e

    def hook(self, ferramenta, entrada):
        return subprocess.run([sys.executable, SCRIPT, "--hook", ferramenta], input=json.dumps(entrada),
                              capture_output=True, text=True, env=self.env())

    def registro(self):
        caminho = os.path.join(self.tmp.name, "state", "semana", "uso-skills.jsonl")
        if not os.path.exists(caminho):
            return []
        with open(caminho) as f:
            return [json.loads(l) for l in f]

    def test_registra_chamada_leitura_e_referencia(self):
        r = self.hook("claude", {"hook_event_name": "PreToolUse", "tool_name": "Skill",
                                 "tool_input": {"skill": "semana:create-adr"}, "cwd": self.proj,
                                 "agent_type": "semana:terca-feira"})
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "")
        self.hook("claude", {"hook_event_name": "PreToolUse", "tool_name": "Read", "cwd": self.proj,
                             "tool_input": {"file_path": os.path.join(self.skill, "SKILL.md")}})
        self.hook("claude", {"hook_event_name": "PreToolUse", "tool_name": "Read", "cwd": self.proj,
                             "tool_input": {"file_path": os.path.join(self.skill, "references", "extra.md")}})
        self.hook("claude", {"hook_event_name": "PreToolUse", "tool_name": "Read", "cwd": self.proj,
                             "tool_input": {"file_path": os.path.join(self.proj, "src", "skills", "dominio", "A.java")}})
        reg = self.registro()
        self.assertEqual([(d["skill"], d["como"], d["agente"]) for d in reg],
                         [("create-adr", "chamada", "terca-feira"), ("minha-skill", "leitura", "principal"),
                          ("minha-skill", "referência", "principal")])
        self.assertTrue(all(d["issue"] == "042-filtro-por-categoria" for d in reg))

    def test_cursor_sempre_libera(self):
        r = self.hook("cursor", {"hook_event_name": "beforeReadFile", "file_path": os.path.join(self.skill, "SKILL.md"),
                                 "content": "x", "workspace_roots": [self.proj]})
        self.assertEqual(json.loads(r.stdout), {"permission": "allow"})
        self.assertEqual(self.registro()[0]["ferramenta"], "cursor")
        r = self.hook("cursor", {"hook_event_name": "beforeReadFile", "file_path": "/etc/hosts"})
        self.assertEqual(json.loads(r.stdout), {"permission": "allow"})

    def test_entrada_quebrada_nao_atrapalha(self):
        r = subprocess.run([sys.executable, SCRIPT, "--hook", "claude"], input="{ não é json",
                           capture_output=True, text=True, env=self.env())
        self.assertEqual(r.returncode, 0)

    def test_relatorio(self):
        self.hook("claude", {"hook_event_name": "PreToolUse", "tool_name": "Skill", "cwd": self.proj,
                             "tool_input": {"skill": "minha-skill"}, "agent_type": "semana:segunda-feira"})
        pasta = os.path.join(self.proj, "docs", "042-filtro-por-categoria")
        os.makedirs(pasta)
        with open(os.path.join(pasta, "skills-usadas.md"), "w") as f:
            f.write("# Skills usadas — issue 042\n\n"
                    "- 2026-12-14 · segunda-feira · usadas: spec-funcional (critérios), issue-gitlab (buscar a issue) · sem uso: nenhuma\n"
                    "- 2026-12-14 · quarta-feira · usadas: test-plan (plano) · sem uso: the-fool\n")
        r = subprocess.run([sys.executable, SCRIPT, "--relatorio"], capture_output=True, text=True,
                           env=self.env(), cwd=self.proj)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(self.proj, ".semana", "relatorio-skills.md")) as f:
            texto = f.read()
        self.assertIn("### segunda-feira", texto)
        self.assertIn("| minha-skill | não | 106 (+50) | 1 |", texto)
        self.assertIn("| spec-funcional | sim |", texto)
        self.assertIn("| the-fool |", texto)
        self.assertIn("042-filtro-por-categoria", texto)
        self.assertNotIn("recomend", texto.split("não recomenda")[1].lower())


if __name__ == "__main__":
    unittest.main(verbosity=1)
