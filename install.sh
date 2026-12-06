#!/usr/bin/env bash
# Instala a skill do atendente Vidal e a ferramenta da Bridge.
# Uso: bash install.sh [--yes]
# Rode a partir da raiz do repositório clonado.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
SKILL_DIR="$HOME/workspace/custom-skills/vidalfood-attendant"
CONN_DIR="$HOME/workspace/custom-connectors/custom.vidalfood-attendant"
SCRIBE_SKILL_DIR="$HOME/workspace/custom-skills/transcrever-audio"

mkdir -p "$SKILL_DIR" "$CONN_DIR/bin" "$SCRIBE_SKILL_DIR" "$HOME/.muse-bridge"

cp "$ROOT/skills/vidalfood-attendant/SKILL.md" "$SKILL_DIR/SKILL.md"
cp "$ROOT/skills/vidalfood-attendant/skill.yaml" "$SKILL_DIR/skill.yaml"
cp "$ROOT/skills/transcrever-audio/SKILL.md" "$SCRIBE_SKILL_DIR/SKILL.md"
cp "$ROOT/skills/transcrever-audio/skill.yaml" "$SCRIBE_SKILL_DIR/skill.yaml"
cp "$ROOT/bin/bridge.py" "$CONN_DIR/bin/bridge.py"
cp "$ROOT/bin/scribe.py" "$CONN_DIR/bin/scribe.py"
cp "$ROOT/worker-prompt.md" "$CONN_DIR/worker-prompt.md"
chmod +x "$CONN_DIR/bin/bridge.py" "$CONN_DIR/bin/scribe.py"

cat <<'EOF'
Instalado:
  - skill do atendente em ~/workspace/custom-skills/vidalfood-attendant/
  - skill de transcrição em ~/workspace/custom-skills/transcrever-audio/
  - ferramenta em ~/workspace/custom-connectors/custom.vidalfood-attendant/bin/bridge.py
  - transcritor em ~/workspace/custom-connectors/custom.vidalfood-attendant/bin/scribe.py
  - instruções em ~/workspace/custom-connectors/custom.vidalfood-attendant/worker-prompt.md

Falta só a configuração, que nunca vai para o repositório:
  1. Coloque a chave da Bridge em ~/.muse-bridge/bridge-key
     (no servidor, no arquivo /opt/vidalfood/supabase-project/.env, linha MUSE_BRIDGE_KEY)
  2. Crie ~/.muse-bridge/<slug>.json com store_token, store_id, store_slug e bridge_url
     (o token e o store_id são os da query do link do painel: Gestão > WhatsApp, seção "Vidal (Muse)")
  3. Para transcrever áudios com o ElevenLabs Scribe, coloque a chave da API em ~/.elevenlabs/api_key
     (uma linha, só a chave — nunca no repositório nem no chat)
  4. Confira com: python3 ~/workspace/custom-connectors/custom.vidalfood-attendant/bin/bridge.py --store <slug> inbox --phone <telefone> --limit 5

Depois é só seguir a skill: inbox a cada 5 segundos, varredura de segurança a cada 25.
EOF
