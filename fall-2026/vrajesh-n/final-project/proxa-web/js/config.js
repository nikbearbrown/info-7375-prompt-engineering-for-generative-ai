// Public settings. The Google OAuth Client ID is meant to be public (it identifies the app, it is not a secret).
// Create it at Google Cloud Console > APIs & Services > Credentials > OAuth client ID > Web application,
// with Authorized JavaScript origins http://localhost:8080 and https://proxafor.me.
// The extension trusts only localhost:8080 and proxafor.me (S12), never the shared github.io origin
// While it is empty, the sign-in page says Google sign-in is not set up.
export const GOOGLE_CLIENT_ID = '664072403978-k47bgi75osd1v46biun9286kqgbdgq7t.apps.googleusercontent.com';

// C15: the one-click Proxa Connector for Windows, built by GitHub Actions and attached to the latest release.
export const CONNECTOR_DOWNLOAD = 'https://github.com/Vrajesh-works/agent-proxa/releases/latest/download/ProxaConnector.exe';
// C15d: the extension's Chrome Web Store page. Empty until the listing is published; then Models links it.
export const EXTENSION_STORE_URL = '';
