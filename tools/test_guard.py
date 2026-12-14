#!/usr/bin/env python3
"""Testes do guard da semana.  Rode na raiz do repositório:  python3 tools/test_guard.py"""
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest

GUARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugins", "semana",
                     "skills", "configurar-guards", "scripts", "guard.py")


def gerar_cpf(rnd):
    n = [rnd.randint(0, 9) for _ in range(9)]
    for k in (9, 10):
        n.append((sum(n[i] * (k + 1 - i) for i in range(k)) * 10) % 11 % 10)
    s = "".join(map(str, n))
    return "%s.%s.%s-%s" % (s[:3], s[3:6], s[6:9], s[9:])


def gerar_cnpj(rnd):
    n = [rnd.randint(0, 9) for _ in range(12)]
    p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    for pesos in (p1, [6] + p1):
        r = sum(a * b for a, b in zip(n, pesos)) % 11
        n.append(0 if r < 2 else 11 - r)
    s = "".join(map(str, n))
    return "%s.%s.%s/%s-%s" % (s[:2], s[2:5], s[5:8], s[8:12], s[12:])


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = os.path.join(self.tmp.name, "home")
        self.proj = os.path.join(self.tmp.name, "home", "proj")
        os.makedirs(os.path.join(self.proj, "src"))
        os.makedirs(os.path.join(self.proj, "src", "test"))
        os.makedirs(os.path.join(self.home, ".ssh"))
        self.rnd = random.Random(42)
        self.escrever(".env", "DB_PASSWORD=supersecreta\n")
        self.escrever(".env.example", "DB_PASSWORD=\n")
        self.escrever("src/App.java", "class App {}\n")
        self.escrever("../.ssh/id_rsa", "-----BEGIN OPENSSH PRIVATE KEY-----\nabc\n")

    def tearDown(self):
        self.tmp.cleanup()

    def escrever(self, rel, texto):
        caminho = os.path.normpath(os.path.join(self.proj, rel))
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with open(caminho, "w") as f:
            f.write(texto)
        return caminho

    def env(self, var="CLAUDE_PROJECT_DIR"):
        e = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "CURSOR_PROJECT_DIR")}
        e.update({"HOME": self.home, var: self.proj, "XDG_STATE_HOME": os.path.join(self.tmp.name, "state")})
        return e

    def hook(self, ferramenta, entrada):
        r = subprocess.run([sys.executable, GUARD, "--ferramenta", ferramenta], input=json.dumps(entrada),
                           capture_output=True, text=True, env=self.env(), cwd=self.proj)
        saida = json.loads(r.stdout) if r.stdout.strip() else None
        return r.returncode, saida, r.stderr

    def claude_pre(self, tool, **ti):
        return self.hook("claude", {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": ti,
                                    "cwd": self.proj})

    def negado(self, resultado):
        _, saida, _ = resultado
        return bool(saida) and saida.get("hookSpecificOutput", {}).get("permissionDecision") == "deny"


class TestClaude(Base):
    def test_le_env_bloqueado_e_exemplo_liberado(self):
        self.assertTrue(self.negado(self.claude_pre("Read", file_path=os.path.join(self.proj, ".env"))))
        self.assertFalse(self.negado(self.claude_pre("Read", file_path=os.path.join(self.proj, ".env.example"))))
        self.assertFalse(self.negado(self.claude_pre("Read", file_path=os.path.join(self.proj, "src/App.java"))))

    def test_chave_ssh_fora_do_projeto(self):
        self.assertTrue(self.negado(self.claude_pre("Read", file_path=os.path.join(self.home, ".ssh/id_rsa"))))

    def test_link_simbolico_para_env(self):
        os.symlink(os.path.join(self.proj, ".env"), os.path.join(self.proj, "src", "config.txt"))
        self.assertTrue(self.negado(self.claude_pre("Read", file_path=os.path.join(self.proj, "src/config.txt"))))

    def test_comandos(self):
        bloqueados = ["cat .env", "cat ./.en?", "grep -r SENHA .env", "less ~/.ssh/id_rsa", "printenv",
                      "env", "export -p", "node -e 'console.log(require(\"fs\").readFileSync(\".env\",\"utf8\"))'",
                      "cp .env /tmp/x", "echo $HOME/.ssh/id_rsa", "gh auth token", "ls; set"]
        for cmd in bloqueados:
            self.assertTrue(self.negado(self.claude_pre("Bash", command=cmd)), cmd)
        liberados = ["ls -la", "cat .env.example", "npm test", "env NODE_ENV=test npm test",
                     "node -e 'console.log(process.env.NODE_ENV)'", "git status", "set -e; mvn test",
                     "cat src/App.java"]
        for cmd in liberados:
            self.assertFalse(self.negado(self.claude_pre("Bash", command=cmd)), cmd)

    def test_dados_pessoais(self):
        cpfs = [gerar_cpf(self.rnd) for _ in range(3)]
        dump = self.escrever("dados/clientes.csv", "nome;cpf\n" + "\n".join("Fulano;%s" % c for c in cpfs))
        self.assertTrue(self.negado(self.claude_pre("Read", file_path=dump)))
        um = self.escrever("src/Exemplo.java", "// exemplo: %s\n" % cpfs[0])
        self.assertFalse(self.negado(self.claude_pre("Read", file_path=um)), "um CPF só não bloqueia (minimo 2)")
        teste = self.escrever("src/test/ClienteTest.java", "\n".join(cpfs))
        self.assertFalse(self.negado(self.claude_pre("Read", file_path=teste)), "testes são ignorados")
        invalidos = self.escrever("src/Ids.java", "111.111.111-11 123.456.789-00 000.000.000-00")
        self.assertFalse(self.negado(self.claude_pre("Read", file_path=invalidos)), "dígito verificador")

    def test_cnpj_numerico_e_alfanumerico(self):
        a = gerar_cnpj(self.rnd)
        b = gerar_cnpj(self.rnd)
        arq = self.escrever("dados/empresas.txt", "%s\n%s\n12.ABC.345/01DE-35\n" % (a, b))
        self.assertTrue(self.negado(self.claude_pre("Read", file_path=arq)))
        import importlib.util
        spec = importlib.util.spec_from_file_location("guard", GUARD)
        g = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(g)
        self.assertTrue(g.cnpj_valido("12.ABC.345/01DE-35"))  # exemplo da Receita
        self.assertFalse(g.cnpj_valido("12.ABC.345/01DE-36"))

    def test_segredo_no_arquivo_mesmo_em_teste(self):
        arq = self.escrever("src/test/Config.java", 'String t = "ghp_' + "a" * 36 + '";')
        self.assertTrue(self.negado(self.claude_pre("Read", file_path=arq)))

    def test_cartao_de_teste_permitido(self):
        arq = self.escrever("src/Pag.java", "4111 1111 1111 1111")
        self.assertFalse(self.negado(self.claude_pre("Read", file_path=arq)))

    def test_escrita_na_config_bloqueada(self):
        self.assertTrue(self.negado(self.claude_pre("Write", file_path=os.path.join(self.proj, ".semana/guards.json"), content="{}")))
        self.assertTrue(self.negado(self.claude_pre("Edit", file_path=os.path.join(self.proj, ".env"), old_string="a", new_string="b")))
        self.assertFalse(self.negado(self.claude_pre("Write", file_path=os.path.join(self.proj, ".semana/guards.proposto.json"), content="{}")))
        self.assertTrue(self.negado(self.claude_pre("Bash", command="mv .semana/guards.proposto.json .semana/guards.json")))
        self.assertFalse(self.negado(self.claude_pre("Bash", command="cat .semana/guards.json")))

    def test_grep(self):
        self.assertTrue(self.negado(self.claude_pre("Grep", pattern="SENHA", path=os.path.join(self.proj, ".env"))))
        self.assertTrue(self.negado(self.claude_pre("Grep", pattern="SENHA", path=self.proj, glob=".env*")))
        self.assertFalse(self.negado(self.claude_pre("Grep", pattern="class", path=self.proj, glob="*.java")))

    def test_mascara_saida_do_terminal(self):
        cpf = gerar_cpf(self.rnd)
        r = self.hook("claude", {"hook_event_name": "PostToolUse", "tool_name": "Bash",
                                 "tool_input": {"command": "psql -c 'select * from cliente'"},
                                 "tool_response": {"stdout": "id | cpf\n1 | %s\n" % cpf, "stderr": "",
                                                   "interrupted": False, "isImage": False}})
        saida = r[1]["hookSpecificOutput"]
        self.assertNotIn(cpf, saida["updatedToolOutput"]["stdout"])
        self.assertIn("[CPF removido pelo guard]", saida["updatedToolOutput"]["stdout"])
        self.assertEqual(set(saida["updatedToolOutput"]), {"stdout", "stderr", "interrupted", "isImage"})
        sem = self.hook("claude", {"hook_event_name": "PostToolUse", "tool_name": "Bash",
                                   "tool_response": {"stdout": "ok", "stderr": "", "interrupted": False, "isImage": False}})
        self.assertIsNone(sem[1])

    def test_config_do_projeto(self):
        os.makedirs(os.path.join(self.proj, ".semana"))
        with open(os.path.join(self.proj, ".semana/guards.json"), "w") as f:
            json.dump({"arquivos_protegidos": ["dumps/**"],
                       "detectores": {"email": {"ativo": True, "minimo": 1}},
                       "padroes_personalizados": [{"nome": "matricula", "regex": r"\bMAT-\d{6}\b", "minimo": 1}]}, f)
        d = self.escrever("dumps/base.sql", "insert ...")
        self.assertTrue(self.negado(self.claude_pre("Read", file_path=d)))
        e = self.escrever("src/Contato.java", "fulano@empresa.com.br")
        self.assertTrue(self.negado(self.claude_pre("Read", file_path=e)))
        m = self.escrever("src/Aluno.java", "MAT-123456")
        self.assertTrue(self.negado(self.claude_pre("Read", file_path=m)))

    def test_config_invalida_bloqueia(self):
        os.makedirs(os.path.join(self.proj, ".semana"))
        with open(os.path.join(self.proj, ".semana/guards.json"), "w") as f:
            f.write("{ quebrado")
        code, _, err = self.claude_pre("Read", file_path=os.path.join(self.proj, "src/App.java"))
        self.assertEqual(code, 2)
        self.assertIn("guards.json", err)


class TestCursor(Base):
    def test_leitura_e_terminal(self):
        _, s, _ = self.hook("cursor", {"hook_event_name": "beforeReadFile", "file_path": os.path.join(self.proj, ".env"),
                                       "content": "X=1", "workspace_roots": [self.proj]})
        self.assertEqual(s["permission"], "deny")
        self.assertEqual(set(s), {"permission", "user_message"})
        _, s, _ = self.hook("cursor", {"hook_event_name": "beforeReadFile", "file_path": os.path.join(self.proj, "src/App.java"),
                                       "content": "class App {}"})
        self.assertEqual(s, {"permission": "allow"})
        _, s, _ = self.hook("cursor", {"hook_event_name": "beforeShellExecution", "command": "cat .env", "cwd": self.proj})
        self.assertEqual(s["permission"], "deny")
        _, s, _ = self.hook("cursor", {"hook_event_name": "beforeShellExecution", "command": "npm test", "cwd": self.proj})
        self.assertEqual(s, {"permission": "allow"})

    def test_pre_tool_use(self):
        _, s, _ = self.hook("cursor", {"hook_event_name": "preToolUse", "tool_name": "Write",
                                       "tool_input": {"file_path": os.path.join(self.proj, ".semana/guards.json")}})
        self.assertEqual(s["permission"], "deny")
        _, s, _ = self.hook("cursor", {"hook_event_name": "preToolUse", "tool_name": "Delete",
                                       "tool_input": {"path": os.path.join(self.proj, "src/App.java")}})
        self.assertEqual(s, {"permission": "allow"})


class TestCli(Base):
    def test_testar_e_verificar(self):
        r = subprocess.run([sys.executable, GUARD, "--testar", ".env", "src/App.java"], capture_output=True,
                           text=True, env=self.env(), cwd=self.proj)
        self.assertIn(".env: BLOQUEADO", r.stdout)
        self.assertIn("src/App.java: liberado", r.stdout)
        cfg = self.escrever(".semana/guards.proposto.json", json.dumps({"comandos_bloqueados": ["(["]}))
        r = subprocess.run([sys.executable, GUARD, "--verificar-config", cfg], capture_output=True, text=True, env=self.env())
        self.assertEqual(r.returncode, 1)
        self.assertIn("regex inválida", r.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=1)
