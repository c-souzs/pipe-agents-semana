#!/usr/bin/env bash
# Instala o fluxo "semana" no Cursor (Grok Build).
#   Subagentes -> ~/.cursor/agents/
#   Skills     -> ~/.agents/skills/   (lida pela janela de agentes e pelo terminal)
# Rode de dentro do repositório:  bash cursor/instalar.sh
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
AGENTS_DIR="$HOME/.cursor/agents"
SKILLS_DIR="$HOME/.agents/skills"

mkdir -p "$AGENTS_DIR" "$SKILLS_DIR"

echo "== Subagentes =="
cp "$REPO"/cursor/agents/*.md "$AGENTS_DIR"/
ls "$REPO"/cursor/agents/

echo "== Skills =="
for dir in "$REPO"/plugins/semana/skills/*/; do
  nome="$(basename "$dir")"
  [ "$nome" = "iniciar" ] && continue          # no Cursor o coordenador se chama "semana"
  rm -rf "$SKILLS_DIR/$nome"
  cp -r "$dir" "$SKILLS_DIR/$nome"
done
rm -rf "$SKILLS_DIR/semana"
cp -r "$REPO"/cursor/skills/semana "$SKILLS_DIR/semana"

# caminhos que no plugin apontam para a pasta do plugin, e comandos sem o prefixo do plugin
for dir in "$REPO"/plugins/semana/skills/*/; do
  nome="$(basename "$dir")"
  [ "$nome" = "iniciar" ] && continue
  find "$SKILLS_DIR/$nome" -name '*.md' | while read -r f; do
    sed -i.bak -e 's#${CLAUDE_PLUGIN_ROOT}/skills/#~/.agents/skills/#g' \
               -e 's#/semana:iniciar#/semana#g' -e 's#/semana:#/#g' "$f" && rm -f "$f.bak"
  done
done

ls "$SKILLS_DIR"

echo "== Guard (hooks) =="
# Junta as entradas do guard ao ~/.cursor/hooks.json sem apagar hooks que você já tenha.
HOOKS="$HOME/.cursor/hooks.json"
[ -f "$HOOKS" ] && cp "$HOOKS" "$HOOKS.bak-$(date +%Y%m%d%H%M%S)"
python3 - "$REPO/cursor/hooks.json" "$HOOKS" "$HOME" <<'PY'
import json, os, sys
modelo, destino, home = sys.argv[1], sys.argv[2], sys.argv[3]
novo = json.load(open(modelo, encoding="utf-8"))
atual = json.load(open(destino, encoding="utf-8")) if os.path.isfile(destino) else {"version": 1, "hooks": {}}
atual.setdefault("version", 1)
hooks = atual.setdefault("hooks", {})
MARCAS = ("configurar-guards/scripts/guard.py", "relatorio-skills/scripts/uso_skills.py")
for evento, lista in hooks.items():
    hooks[evento] = [h for h in lista if not any(m in h.get("command", "") for m in MARCAS)]
for evento, lista in novo["hooks"].items():
    for h in lista:
        h = dict(h, command=h["command"].replace("$HOME", home))
        hooks.setdefault(evento, []).append(h)
hooks = {k: v for k, v in hooks.items() if v}
atual["hooks"] = hooks
with open(destino, "w", encoding="utf-8") as f:
    json.dump(atual, f, ensure_ascii=False, indent=2)
print("hooks do guard e do registro de skills em", destino)
PY
python3 "$SKILLS_DIR/configurar-guards/scripts/guard.py" --testar-comando "cat .env" >/dev/null && echo "guard respondendo"
echo
echo "Pronto. Abra uma conversa nova no Cursor, na pasta raiz do projeto, e use: /semana issue <número>"
