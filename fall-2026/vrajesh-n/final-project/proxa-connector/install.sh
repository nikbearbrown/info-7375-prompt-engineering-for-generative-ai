#!/bin/sh
# Installs the Proxa Connector for the current macOS/Linux user.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
NAME=com.proxa.connector
NODE=$(command -v node) || { echo "Node.js is required (https://nodejs.org)"; exit 1; }
# The unpacked extension's id and the Chrome Web Store one (store).
# The folder is passed as an argument, never written into the code, so any folder name works (C18q).
ORIGINS=$("$NODE" -e 'const j=require(require("path").join(process.argv[1],"extension-id.json"));console.log([j.id,j.store].map(i=>JSON.stringify("chrome-extension://"+i+"/")).join(","))' "$HERE")
IDS=$("$NODE" -e 'const j=require(require("path").join(process.argv[1],"extension-id.json"));console.log(j.id+" (unpacked) and "+j.store+" (Chrome Web Store)")' "$HERE")
printf '#!/bin/sh\nexec "%s" "%s/host.js" "$@"\n' "$NODE" "$HERE" > "$HERE/host.sh"
chmod +x "$HERE/host.sh"
put() {
  mkdir -p "$1"
  printf '{"name":"%s","description":"Proxa Connector","path":"%s/host.sh","type":"stdio","allowed_origins":[%s]}\n' "$NAME" "$HERE" "$ORIGINS" > "$1/$NAME.json"
}
if [ "$(uname)" = "Darwin" ]; then
  A="$HOME/Library/Application Support"
  put "$A/Google/Chrome/NativeMessagingHosts"
  put "$A/Microsoft Edge/NativeMessagingHosts"
  put "$A/BraveSoftware/Brave-Browser/NativeMessagingHosts"
  put "$A/Chromium/NativeMessagingHosts"
else
  put "$HOME/.config/google-chrome/NativeMessagingHosts"
  put "$HOME/.config/chromium/NativeMessagingHosts"
  put "$HOME/.config/microsoft-edge/NativeMessagingHosts"
  put "$HOME/.config/BraveSoftware/Brave-Browser/NativeMessagingHosts"
fi
echo "Proxa Connector installed for the Proxa extension: $IDS. Restart Chrome if it was open."
command -v claude >/dev/null || command -v codex >/dev/null || echo "No model tool found. Install Claude Code or Codex CLI and sign in, then connect it in Proxa, Profile, Models."