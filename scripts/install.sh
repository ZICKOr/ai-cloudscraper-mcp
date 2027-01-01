#!/usr/bin/env bash
# ai-cloudscraper-mcp one-line installer (run: curl -fsSL https://raw.githubusercontent.com/ZICKOr/ai-cloudscraper-mcp/main/scripts/install.sh | bash)
# Installs Python package and configures MCP servers for detected agents.

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

log() { echo -e "${CYAN}[ai-cloudscraper-mcp]${NC} $*"; }
ok() { echo -e "${GREEN}[ai-cloudscraper-mcp]${NC} $*"; }
warn() { echo -e "${YELLOW}[ai-cloudscraper-mcp]${NC} $*"; }
fail() { echo -e "${RED}[ai-cloudscraper-mcp]${NC} $*" >&2; exit 1; }

# --- preflight ---------------------------------------------------------------
log "Checking prerequisites..."

# Check Python
PYTHON_CMD=""
for cmd in python3 python; do
    if command -v "$cmd" >/dev/null 2>&1; then
        PYTHON_CMD="$cmd"
        break
    fi
done
[[ -z "$PYTHON_CMD" ]] && fail "Python not found. Install Python 3.10+ (https://python.org) and re-run."

PY_VER=$("$PYTHON_CMD" --version 2>&1 | sed -E 's/Python\s+//; s/[^0-9.].*//')
PY_MAJOR=$(echo "$PY_VER" | cut -d. -f1)
PY_MINOR=$(echo "$PY_VER" | cut -d. -f2)
if [[ "$PY_MAJOR" -lt 3 ]] || [[ "$PY_MAJOR" -eq 3 && "$PY_MINOR" -lt 10 ]]; then
    fail "Python $PY_VER too old (need 3.10+)."
fi
ok "Python $PY_VER found at $(command -v "$PYTHON_CMD")"

# Check pip
PIP_CMD=""
for cmd in pip3 pip; do
    if command -v "$cmd" >/dev/null 2>&1; then
        PIP_CMD="$cmd"
        break
    fi
done
[[ -z "$PIP_CMD" ]] && fail "pip not found. Ensure Python includes pip."
ok "pip found at $(command -v "$PIP_CMD")"

# --- install package ---------------------------------------------------------
log "Installing package via pip from GitHub..."
"$PIP_CMD" install --upgrade "git+https://github.com/ZICKOr/ai-cloudscraper-mcp.git" || fail "pip install failed."

# Verify installation
"$PYTHON_CMD" -c "import mcp_server; print('OK')" >/dev/null 2>&1 || fail "Installation verification failed."
ok "Package installed successfully"

# --- configure MCP for detected agents ---------------------------------------
log "Detecting and configuring agents..."

CONFIGURED=()

# Helper: add MCP server to JSON config
add_mcp_server() {
    local config_file="$1"
    local key="$2"        # "mcp.servers" or "mcpServers"
    local server_name="$3"
    local server_config="$4"  # JSON string

    if [[ ! -f "$config_file" ]]; then
        return 1
    fi

    # Use jq if available, otherwise use python
    if command -v jq >/dev/null 2>&1; then
        jq --arg name "$server_name" --argjson config "$server_config" \
           ".[\"$key\"] += {(\$name): \$config}" "$config_file" > "${config_file}.tmp" && mv "${config_file}.tmp" "$config_file"
    else
        "$PYTHON_CMD" -c "
import json, sys
with open('$config_file') as f:
    data = json.load(f)
keys = '$key'.split('.')
d = data
for k in keys[:-1]:
    d = d.setdefault(k, {})
d[keys[-1]] = d.get(keys[-1], {})
d[keys[-1]]['$server_name'] = $server_config
with open('$config_file', 'w') as f:
    json.dump(data, f, indent=2)
"
    fi
}

# OpenCode
OPENCODE_CONFIG="$HOME/.config/opencode/opencode.json"
if [[ -f "$OPENCODE_CONFIG" ]]; then
    log "Found OpenCode config at $OPENCODE_CONFIG"
    add_mcp_server "$OPENCODE_CONFIG" "mcp.servers" "ai-cloudscraper" '{"type":"local","command":["ai-cloudscraper-mcp"],"enabled":true}' \
        && CONFIGURED+=("OpenCode") && ok "Configured OpenCode"
fi

# Claude Desktop
for CLAUDE_CONFIG in \
    "$HOME/Library/Application Support/Claude/claude_desktop_config.json" \
    "$APPDATA/Claude/claude_desktop_config.json" \
    "$HOME/.config/Claude/claude_desktop_config.json"; do
    if [[ -f "$CLAUDE_CONFIG" ]]; then
        log "Found Claude Desktop config at $CLAUDE_CONFIG"
        add_mcp_server "$CLAUDE_CONFIG" "mcpServers" "ai-cloudscraper" '{"command":"ai-cloudscraper-mcp"}' \
            && CONFIGURED+=("Claude Desktop") && ok "Configured Claude Desktop"
        break
    fi
done

# Cursor
CURSOR_CONFIG="$HOME/.cursor/mcp.json"
if [[ -f "$CURSOR_CONFIG" ]]; then
    log "Found Cursor config at $CURSOR_CONFIG"
    add_mcp_server "$CURSOR_CONFIG" "mcpServers" "ai-cloudscraper" '{"command":"ai-cloudscraper-mcp"}' \
        && CONFIGURED+=("Cursor") && ok "Configured Cursor"
fi

# Continue.dev
CONTINUE_CONFIG="$HOME/.continue/config.json"
if [[ -f "$CONTINUE_CONFIG" ]]; then
    log "Found Continue config at $CONTINUE_CONFIG"
    add_mcp_server "$CONTINUE_CONFIG" "mcpServers" "ai-cloudscraper" '{"command":"ai-cloudscraper-mcp"}' \
        && CONFIGURED+=("Continue.dev") && ok "Configured Continue.dev"
fi

# VS Code
VSCODE_CONFIG="$HOME/.vscode/mcp.json"
if [[ -f "$VSCODE_CONFIG" ]]; then
    log "Found VS Code config at $VSCODE_CONFIG"
    add_mcp_server "$VSCODE_CONFIG" "mcpServers" "ai-cloudscraper" '{"command":"ai-cloudscraper-mcp"}' \
        && CONFIGURED+=("VS Code") && ok "Configured VS Code"
fi

# --- summary -----------------------------------------------------------------
echo
echo -e "${CYAN}==========================================${NC}"
echo -e "${GREEN}ai-cloudscraper-mcp installed successfully!${NC}"
echo -e "${CYAN}==========================================${NC}"
echo
echo "Package: ai-cloudscraper-mcp (12 MCP tools)"
echo "Command: ai-cloudscraper-mcp"
echo
if [[ ${#CONFIGURED[@]} -gt 0 ]]; then
    echo -e "${GREEN}Auto-configured agents: ${CONFIGURED[*]}${NC}"
    echo "Restart your agents to activate the MCP server."
else
    echo -e "${YELLOW}No supported agents detected. Configure manually:${NC}"
    echo "  OpenCode:     Add to ~/.config/opencode/opencode.json"
    echo "  Claude:       Add to claude_desktop_config.json"
    echo "  Cursor:       Add to ~/.cursor/mcp.json"
    echo "  Continue:     Add to ~/.continue/config.json"
fi
echo
echo -e "${CYAN}Test: ai-cloudscraper-mcp${NC}"
echo -e "${CYAN}Docs: https://github.com/ZICKOr/ai-cloudscraper-mcp${NC}"