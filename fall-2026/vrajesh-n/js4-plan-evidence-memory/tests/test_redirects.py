"""A redirect must not be followed: the allow-list checks the URL we asked for, not where a server sends us."""
import http.server
import threading
import unittest
import urllib.error
import urllib.request

from earlybird import tools


class Handler(http.server.BaseHTTPRequestHandler):
    hits = []

    def do_GET(self):
        Handler.hits.append(self.path)
        if self.path == "/start":
            self.send_response(302)
            self.send_header("Location", "/elsewhere")
            self.end_headers()
        else:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"reached the redirect target")

    def log_message(self, *a):
        pass


class RedirectTests(unittest.TestCase):
    def setUp(self):
        Handler.hits = []
        self.srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.srv.server_port}"

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def test_default_opener_refuses_a_redirect(self):
        req = urllib.request.Request(self.base + "/start")
        with self.assertRaises(urllib.error.HTTPError) as cm:
            tools.open_no_redirect(req, timeout=5)
        self.assertEqual(cm.exception.code, 302)
        self.assertEqual(Handler.hits, ["/start"], "the redirect target must never be requested")

    def test_plain_200_still_works(self):
        with tools.open_no_redirect(urllib.request.Request(self.base + "/elsewhere"), timeout=5) as r:
            self.assertEqual(r.read(), b"reached the redirect target")

    def test_tools_and_agent_default_to_the_refusing_opener(self):
        import inspect
        from earlybird import agent
        self.assertIs(inspect.signature(tools.Tools.__init__).parameters["opener"].default, tools.open_no_redirect)
        self.assertIn("open_no_redirect", inspect.getsource(agent.run))


if __name__ == "__main__":
    unittest.main()
