#!/usr/bin/env bash
# Instala a skill do atendente Vidal e a ferramenta da Bridge.
# Uso: bash install.sh [--yes]
# Rode a partir da raiz do repositório clonado.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
SKILL_DIR="$HOME/workspace/custom-skills/vidalfood-attendant"
CONN_DIR="$HOME/workspace/custom-connectors/custom.vidalfood-attendant"

mkdir -p "$SKILL_DIR" "$CONN_DIR/bin" "$HOME/.muse-bridge"

cp "$ROOT/skills/vidalfood-attendant/SKILL.md" "$SKILL_DIR/SKILL.md"
cp "$ROOT/skills/vidalfood-attendant/skill.yaml" "$SKILL_DIR/skill.yaml"
cp "$ROOT/bin/bridge.py" "$CONN_DIR/bin/bridge.py"
cp "$ROOT/worker-prompt.md" "$CONN_DIR/worker-prompt.md"
chmod +x "$CONN_DIR/bin/bridge.py"

cat <<'EOF'
Instalado:
  - skill em ~/workspace/custom-skills/vidalfood-attendant/
  - ferramenta em ~/workspace/custom-connectors/custom.vidalfood-attendant/bin/bridge.py
  - instruções em ~/workspace/custom-connectors/custom.vidalfood-attendant/worker-prompt.md

Falta só a configuração, que nunca vai para o repositório:
  1. Coloque a chave da Bridge em ~/.muse-bridge/bridge-key
     (no servidor, no arquivo /opt/vidalfood/supabase-project/.env, linha MUSE_BRIDGE_KEY)
  2. Crie ~/.muse-bridge/<slug>.json com store_token, store_id, store_slug e bridge_url
     (o token e o store_id são os da query do link do painel: Gestão > WhatsApp, seção "Vidal (Muse)")
  3. Confira com: python3 ~/workspace/custom-connectors/custom.vidalfood-attendant/bin/bridge.py --store <slug> inbox --phone <telefone> --limit 5

Depois é só seguir a skill: inbox a cada 5 segundos, varredura de segurança a cada 25.
EOF
