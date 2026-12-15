import os
import subprocess
import sys
import unittest


class ProxyBindTests(unittest.TestCase):
    def run_import(self, module, host=None):
        env = os.environ.copy()
        env.pop("PROXY_HOST", None)
        if host is not None:
            env["PROXY_HOST"] = host
        return subprocess.run(
            [sys.executable, "-c", f"import {module}; print({module}.HOST)"],
            check=False,
            capture_output=True,
            text=True,
            env=env,
        )

    def test_proxies_default_to_localhost(self):
        for module in ("proxy", "proxy_without_adapter"):
            with self.subTest(module=module):
                result = self.run_import(module)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "127.0.0.1")

    def test_proxies_accept_private_network_addresses(self):
        for module in ("proxy", "proxy_without_adapter"):
            with self.subTest(module=module):
                result = self.run_import(module, "192.168.1.20")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "192.168.1.20")

    def test_proxies_reject_public_and_unspecified_addresses(self):
        for module in ("proxy", "proxy_without_adapter"):
            for host in ("8.8.8.8", "0.0.0.0"):
                with self.subTest(module=module, host=host):
                    result = self.run_import(module, host)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("PROXY_HOST must be", result.stderr)


if __name__ == "__main__":
    unittest.main()
