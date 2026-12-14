#!/usr/bin/env python3
"""Testes do registro e do relatório de tokens.  Rode na raiz:  python3 tools/test_uso_tokens.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugins", "semana",
                      "skills", "relatorio-tokens", "scripts", "uso_tokens.py")


def msg(mid, req, entrada, saida, modelo="claude-opus-5-5", sidechain=False, cache_leitura=0):
    return json.dumps({"type": "assistant", "requestId": req, "isSidechain": sidechain,
                       "message": {"id": mid, "model": modelo, "role": "assistant",
                                   "usage": {"input_tokens": entrada, "output_tokens": saida,
                                             "cache_creation_input_tokens": 0, "cache_read_input_tokens": cache_leitura}}})


class TestUsoTokens(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.proj = os.path.join(self.tmp.name, "proj")
        os.makedirs(self.proj)

    def tearDown(self):
        self.tmp.cleanup()

    def env(self):
        e = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        e.update({"CLAUDE_PROJECT_DIR": self.proj, "XDG_STATE_HOME": os.path.join(self.tmp.name, "state"),
                  "HOME": self.tmp.name})
        return e

    def transcript(self, nome, linhas):
        p = os.path.join(self.tmp.name, nome)
        with open(p, "w") as f:
            f.write("\n".join(linhas) + "\n")
        return p

    def hook(self, entrada):
        return subprocess.run([sys.executable, SCRIPT, "--hook"], input=json.dumps(entrada),
                              capture_output=True, text=True, env=self.env())

    def registro(self):
        p = os.path.join(self.tmp.name, "state", "semana", "uso-tokens.jsonl")
        if not os.path.exists(p):
            return []
        with open(p) as f:
            return [json.loads(l) for l in f]

    def test_subagente_soma_sem_duplicar_e_acha_a_issue(self):
        t = self.transcript("agent-a1.jsonl", [
            json.dumps({"type": "user", "message": {"content": "leia docs/042-filtro-por-categoria/spec.md"}}),
            msg("m1", "r1", 1000, 200, cache_leitura=5000),
            msg("m1", "r1", 1000, 200, cache_leitura=5000),  # mesma mensagem em duas linhas
            msg("m2", "r2", 300, 50),
            "linha quebrada {",
        ])
        r = self.hook({"hook_event_name": "SubagentStop", "session_id": "s1", "cwd": self.proj,
                       "agent_id": "a1", "agent_type": "semana:terca-feira", "agent_transcript_path": t})
        self.assertEqual(r.returncode, 0, r.stderr)
        d = self.registro()[0]
        self.assertEqual(d["agente"], "terca-feira")
        self.assertEqual(d["issue"], "042-filtro-por-categoria")
        self.assertEqual(d["tokens"]["input_tokens"], 1300)
        self.assertEqual(d["tokens"]["output_tokens"], 250)
        self.assertEqual(d["tokens"]["cache_read_input_tokens"], 5000)
        self.assertEqual(d["mensagens"], 2)

    def test_coordenador_ignora_sidechain(self):
        t = self.transcript("sessao.jsonl", [msg("m1", "r1", 100, 10, modelo="claude-sonnet-5-5"),
                                            msg("m9", "r9", 99999, 9999, sidechain=True)])
        self.hook({"hook_event_name": "Stop", "session_id": "s1", "cwd": self.proj, "transcript_path": t})
        d = self.registro()[0]
        self.assertEqual((d["agente"], d["tokens"]["input_tokens"]), ("coordenador", 100))

    def test_nunca_atrapalha(self):
        for entrada in ({}, {"hook_event_name": "SubagentStop", "agent_transcript_path": "/nao/existe.jsonl"}):
            r = self.hook(entrada)
            self.assertEqual(r.returncode, 0)
        r = subprocess.run([sys.executable, SCRIPT, "--hook"], input="{ quebrado", capture_output=True,
                           text=True, env=self.env())
        self.assertEqual(r.returncode, 0)

    def test_relatorio_usa_o_ultimo_retrato_de_cada_agente(self):
        t = self.transcript("agent-q.jsonl", [json.dumps({"x": "docs/042-filtro-por-categoria/tests"}), msg("m1", "r1", 100, 10)])
        base = {"hook_event_name": "SubagentStop", "session_id": "s1", "cwd": self.proj, "agent_id": "q1",
                "agent_type": "semana:quarta-feira", "agent_transcript_path": t}
        self.hook(base)
        with open(t, "a") as f:  # retomada: o histórico cresce
            f.write(msg("m2", "r2", 50, 5) + "\n")
        self.hook(base)
        t2 = self.transcript("agent-s.jsonl", [json.dumps({"x": "docs/042-filtro-por-categoria/spec.md"}), msg("n1", "n1", 400, 40)])
        self.hook(dict(base, agent_id="s1", agent_type="semana:segunda-feira", agent_transcript_path=t2))
        r = subprocess.run([sys.executable, SCRIPT, "--relatorio"], capture_output=True, text=True,
                           env=self.env(), cwd=self.proj)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(self.proj, ".semana", "relatorio-tokens.md")) as f:
            texto = f.read()
        self.assertIn("### 042-filtro-por-categoria — 605 tokens", texto)
        self.assertIn("| quarta-feira | 1 | 150 | 0 | 0 | 15 | 165 |", texto)
        self.assertIn("| segunda-feira | 1 | 400 | 0 | 0 | 40 | 440 |", texto)


if __name__ == "__main__":
    unittest.main(verbosity=1)
