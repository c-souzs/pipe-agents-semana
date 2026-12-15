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


class TestRevisao(Base):
    def claude_como(self, papel, tool, **ti):
        return self.hook("claude", {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": ti,
                                    "cwd": self.proj, "agent_type": "semana:" + papel, "agent_id": "x"})

    def test_programas_que_usam_segredos(self):
        open(os.path.join(self.proj, "keystore.p12"), "w").close()
        liberados = ["docker compose --env-file .env up -d", "docker-compose --env-file=.env up",
                     "mvn -Dserver.ssl.key-store=keystore.p12 test", "./mvnw -Dkey=keystore.p12 verify",
                     'grep -rn "com.empresa.api.key" src']
        for cmd in liberados:
            self.assertFalse(self.negado(self.claude_pre("Bash", command=cmd)), cmd)
        bloqueados = ["docker compose --env-file .env config", "docker compose run app cat .env",
                      "docker inspect app", "mvn help:effective-settings", "cat keystore.p12",
                      "docker compose exec app cat /app/.env",
                      "git log -p -- src/Cliente.key"]
        for cmd in bloqueados:
            self.assertTrue(self.negado(self.claude_pre("Bash", command=cmd)), cmd)

    def test_mascaramento_em_saida_de_teste(self):
        cpf = gerar_cpf(self.rnd)
        saida = {"stdout": "expected <%s> but was <null>" % cpf, "stderr": "", "interrupted": False, "isImage": False}
        ev = {"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_input": {"command": "mvn test"},
              "tool_response": saida}
        self.assertIsNotNone(self.hook("claude", ev)[1], "padrão: mascara")
        os.makedirs(os.path.join(self.proj, ".semana"))
        with open(os.path.join(self.proj, ".semana/guards.json"), "w") as f:
            json.dump({"mascarar_saida_de_testes": False}, f)
        self.assertIsNone(self.hook("claude", ev)[1], "desligado: CPF de teste fica legível")
        log = dict(ev, tool_input={"command": "tail -n 40 /tmp/semana/042/P1-testes.log"})
        self.assertIsNone(self.hook("claude", log)[1], "log de teste também")
        token = dict(ev, tool_response=dict(saida, stdout="token ghp_" + "b" * 36))
        self.assertIsNotNone(self.hook("claude", token)[1], "segredo continua mascarado")
        outro = dict(ev, tool_input={"command": "psql -c 'select cpf from cliente'"})
        self.assertIsNotNone(self.hook("claude", outro)[1], "fora de teste continua mascarado")

    def test_papeis_escrita(self):
        doc = os.path.join(self.proj, "docs/042-x/spec.md")
        codigo = os.path.join(self.proj, "src/App.java")
        self.assertFalse(self.negado(self.claude_como("segunda-feira", "Write", file_path=doc, content="x")))
        self.assertTrue(self.negado(self.claude_como("segunda-feira", "Edit", file_path=codigo, old_string="a", new_string="b")))
        self.assertTrue(self.negado(self.claude_como("sexta-feira", "Write", file_path=doc, content="x")))
        rel = os.path.join(self.proj, "docs/042-x/impl/revisoes/P1-r1.md")
        self.assertFalse(self.negado(self.claude_como("sexta-feira", "Write", file_path=rel, content="x")))
        self.assertFalse(self.negado(self.claude_como("quinta-feira", "Edit", file_path=codigo, old_string="a", new_string="b")))
        self.assertFalse(self.negado(self.claude_como("sabado", "Write", file_path=os.path.join(self.proj, ".semana/licoes.md"), content="x")))
        self.assertTrue(self.negado(self.claude_como("sabado", "Write", file_path=os.path.join(self.proj, ".semana/regras-aprendidas.md"), content="x")))
        self.assertFalse(self.negado(self.claude_pre("Write", file_path=os.path.join(self.proj, ".semana/regras-aprendidas.md"), content="x")),
                         "na conversa principal (retrospectiva) pode")

    def test_papeis_comandos(self):
        casos = [
            ("explorador", "rg -n erro src | tee /tmp/explorador/busca.log", False),
            ("explorador", "echo x > src/App.java", True),
            ("explorador", "git checkout main", True),
            ("explorador", "git log --oneline -n 5", False),
            ("sexta-feira", "mvn test > /tmp/semana/042/P1-r1-testes.log 2>&1", False),
            ("sexta-feira", "sed -i 's/a/b/' src/App.java", True),
            ("sexta-feira", "git stash", True),
            ("quinta-feira", "git commit -m 'P1'", False),
            ("quinta-feira", "git push origin 042-x", True),
            ("quinta-feira", "glab mr create --title x", True),
            ("sabado", "git push -u origin 042-x", False),
            ("sabado", "git push --force origin 042-x", True),
            ("sabado", "git commit -m x", True),
            ("sabado", "glab mr create --title x", False),
            ("segunda-feira", "mkdir -p docs/042-x/assets", False),
            ("segunda-feira", "rm -rf src", True),
            ("terca-feira", "python3 scripts/validar.py docs/042-x/tech/tech-plan.md", False),
            ("quinta-feira", "git -C . push origin 042-x", True),
            ("quinta-feira", "git --git-dir=.git push", True),
            ("quinta-feira", "git -c user.name=x commit -m 'P1'", False),
            ("explorador", "git -C ../outro-repo log --oneline", False),
            ("explorador", "git -C ../outro-repo checkout main", True),
            ("domingo", "cp /tmp/explorador/planejamento/sprint/42.md docs/planejamento/2026-12-14-sprint/issues/", False),
            ("domingo", "glab api --method POST projects/1/issues/3/links -f target_issue_iid=4", False),
            ("domingo", "echo x > docs/042-x/spec.md", True),
            ("domingo", "git commit -m x", True),
            ("terca-feira", "python3 %s/.claude/plugins/cache/m/semana/abc/skills/tlc-plan/scripts/validate_plan.py docs/042-x/tech/tech-plan.md" % self.home, False),
        ]
        for papel, cmd, bloqueia in casos:
            self.assertEqual(self.negado(self.claude_como(papel, "Bash", command=cmd)), bloqueia, "%s: %s" % (papel, cmd))


    def test_configuracao_de_seguranca_so_bloqueia_escrita(self):
        plug = os.path.join(self.home, ".claude", "plugins", "cache", "m", "semana", "abc")
        liberados = ["python3 %s/skills/tlc-plan/scripts/validate_plan.py docs/042-x/tech/tech-plan.md" % plug,
                     "bash %s/skills/diagnosing-bugs/scripts/hitl-loop.template.sh" % plug,
                     "cat .semana/guards.json", "jq . .semana/guards.json", "cp .semana/guards.json /tmp/copia.json"]
        for cmd in liberados:
            self.assertFalse(self.negado(self.claude_pre("Bash", command=cmd)), cmd)
        bloqueados = ["echo '{}' > .semana/guards.json", "sed -i 's/a/b/' .semana/guards.json",
                      "mv .semana/guards.proposto.json .semana/guards.json", "rm .semana/guards.json",
                      "cp outro.py %s/skills/configurar-guards/scripts/guard.py" % plug,
                      "tee -a ~/.claude/settings.json", "git checkout -- .semana/guards.json",
                      "mv .semana/guards.json /tmp/x"]
        for cmd in bloqueados:
            self.assertTrue(self.negado(self.claude_pre("Bash", command=cmd)), cmd)

    def test_sem_coautoria(self):
        bloqueados = ['git commit -m "feat: x\n\nCo-Authored-By: Claude <noreply@anthropic.com>"',
                      'git -C back commit -m "x" -m "co-authored-by: alguem <a@b.c>"',
                      'glab mr create --title x --description "ok\n\n🤖 Generated with [Claude Code](https://claude.com)"',
                      'git commit -F- <<EOF\nfeat\n\nGenerated with Cursor\nEOF']
        for cmd in bloqueados:
            self.assertTrue(self.negado(self.claude_pre("Bash", command=cmd)), cmd)
        for cmd in ['git commit -m "feat(#42): P1 filtro por categoria"', 'git log --grep="Co-authored-by"']:
            self.assertFalse(self.negado(self.claude_pre("Bash", command=cmd)), cmd)


if __name__ == "__main__":
    unittest.main(verbosity=1)
