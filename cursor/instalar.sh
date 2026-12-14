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

# caminhos que no plugin apontam para a pasta do plugin
grep -rl '${CLAUDE_PLUGIN_ROOT}/skills/' "$SKILLS_DIR" 2>/dev/null | while read -r f; do
  sed -i.bak 's#${CLAUDE_PLUGIN_ROOT}/skills/#~/.agents/skills/#g' "$f" && rm -f "$f.bak"
done

ls "$SKILLS_DIR"
echo
echo "Pronto. Abra uma conversa nova no Cursor, na pasta raiz do projeto, e use: /semana issue <número>"
