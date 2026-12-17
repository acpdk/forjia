#!/usr/bin/env sh
# Install forjia (the forjia toolkit) and link the skills into every detected AI agent.
#
#   From a checkout (works for private repositories):   ./install.sh --local
#   From the repository URL (uses your git credentials): sh install.sh
#   Another fork or branch:  FORJIA_REPO=https://github.com/you/forjia sh install.sh
#
# Any other arguments are passed to `forjia install`, e.g. --agents claude-code,codex --copy.
# Needs network access: it installs uv when missing, then forjia with `uv tool install`.
set -eu

REPO_URL="${FORJIA_REPO:-https://github.com/acpdk/forjia}"
EXTRAS="mcp,images"
UV_INSTALLER="https://astral.sh/uv/install.sh"
MODE="remote"
HERE="$(cd "$(dirname "$0")" && pwd)"

say() { printf 'forjia-install: %s\n' "$*" >&2; }

ensure_uv() {
    if command -v uv >/dev/null 2>&1; then
        return
    fi
    say "uv not found; installing it from $UV_INSTALLER"
    if command -v curl >/dev/null 2>&1; then
        curl -LsSf "$UV_INSTALLER" | sh
    elif command -v wget >/dev/null 2>&1; then
        wget -qO- "$UV_INSTALLER" | sh
    else
        say "Neither curl nor wget is available; install uv by hand: https://docs.astral.sh/uv/"
        exit 3
    fi
    PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
    export PATH
}

install_forjia() {
    if [ "$MODE" = "local" ]; then
        say "installing forjia from the checkout at $HERE (editable)"
        uv tool install --force --editable "forjia[$EXTRAS] @ file://$HERE"
    else
        say "installing forjia from $REPO_URL"
        uv tool install --force "forjia[$EXTRAS] @ git+$REPO_URL"
    fi
    uv tool update-shell >/dev/null 2>&1 || say "add $(uv tool dir --bin) to your PATH"
}

main() {
    PASS=""
    for arg in "$@"; do
        case "$arg" in
            --local) MODE="local" ;;
            -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
            *) PASS="$PASS $arg" ;;
        esac
    done
    ensure_uv
    install_forjia
    FORJIA_BIN="$(uv tool dir --bin)/forjia"
    if [ "$MODE" = "local" ]; then
        PASS="--source $HERE $PASS"
    fi
    # shellcheck disable=SC2086  # PASS holds separate arguments on purpose
    "$FORJIA_BIN" install $PASS
    "$FORJIA_BIN" doctor || say "doctor reported problems; see the JSON above"
    say "done. Restart your AI agent so it loads the skills and the forjia MCP server."
}

main "$@"
