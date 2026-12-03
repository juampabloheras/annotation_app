#!/usr/bin/env bash
set -euo pipefail

if [[ ! -w "${ANNOTATION_DATA_DIR:-/var/data}" ]]; then
    echo "The study data directory must be mounted and writable." >&2
    exit 1
fi

app=(python -m streamlit run app/app.py
     --server.address 0.0.0.0 --server.port "${PORT:-8750}" --server.headless true)

# Keep the initial private deploy reachable over Render SSH while the disk is provisioned.
if [[ -z "${TUNNEL_TOKEN:-}" ]]; then
    exec "${app[@]}"
fi

: "${STREAMLIT_BROWSER_SERVER_ADDRESS:?Set the Cloudflare hostname before enabling the tunnel}"
python - <<'PY'
import sys
sys.path.insert(0, "app")
import auth
from config import CASES_PATH, DATA_DIR

for path in (CASES_PATH, DATA_DIR / "assignments.json"):
    if not path.is_file():
        raise SystemExit(f"Provision {path.name} before enabling the tunnel.")
if not any(account.get("role") == "admin" for account in auth.load_accounts().values()):
    raise SystemExit("Provision an admin account before enabling the tunnel.")
if auth.check_login(auth.DEFAULT_ADMIN_USER, auth.DEFAULT_ADMIN_PASSWORD)[0]:
    raise SystemExit("Rotate the default admin password before enabling the tunnel.")
PY

env -u TUNNEL_TOKEN "${app[@]}" &
app_pid=$!
cloudflared tunnel --no-autoupdate run &
tunnel_pid=$!
trap 'kill "$app_pid" "$tunnel_pid" 2>/dev/null || true' EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
wait -n "$app_pid" "$tunnel_pid"
