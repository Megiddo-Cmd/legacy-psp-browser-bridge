import contextlib
import http.client
import io
import threading
import unittest
from http.server import HTTPServer
from unittest.mock import patch

import proxy
import proxy_without_adapter


class MockResponse:
    status_code = 200
    headers = {"Content-Type": "text/plain"}
    content = b"ok"
    url = "https://example.test/"


class ProxyLoggingTests(unittest.TestCase):
    def request(self, module, method, path, body=b"", failure=None):
        server = HTTPServer(("127.0.0.1", 0), module.ProxyHandler)
        thread = threading.Thread(target=server.serve_forever)
        output = io.StringIO()
        request_method = method.lower()
        mock_options = {"side_effect": failure} if failure else {
            "return_value": MockResponse()
        }

        thread.start()
        try:
            with patch.object(module.requests, request_method, **mock_options):
                with contextlib.redirect_stdout(output):
                    connection = http.client.HTTPConnection(
                        "127.0.0.1",
                        server.server_port,
                    )
                    headers = {"Content-Length": str(len(body))} if method == "POST" else {}
                    connection.request(method, path, body=body, headers=headers)
                    response = connection.getresponse()
                    response.read()
                    connection.close()
        finally:
            server.shutdown()
            thread.join()
            server.server_close()

        return response.status, output.getvalue()

    def test_successful_requests_do_not_log_paths_or_bodies(self):
        for module in (proxy, proxy_without_adapter):
            for method, path, body in (
                ("GET", "/?token=sample-secret", b""),
                ("POST", "/login", b"password=sample-secret"),
            ):
                with self.subTest(module=module.__name__, method=method):
                    status, output = self.request(module, method, path, body)
                    self.assertEqual(status, 200)
                    self.assertEqual(output, "")

    def test_errors_are_logged_without_exception_details(self):
        for module in (proxy, proxy_without_adapter):
            with self.subTest(module=module.__name__):
                status, output = self.request(
                    module,
                    "GET",
                    "/?token=sample-secret",
                    failure=RuntimeError("sample-secret"),
                )
                self.assertEqual(status, 502)
                self.assertIn("[ERROR] GET failed (RuntimeError)", output)
                self.assertNotIn("sample-secret", output)


if __name__ == "__main__":
    unittest.main()
