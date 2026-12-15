import unittest
from pathlib import Path

from bs4 import BeautifulSoup

from legacy_adapter import transform_html


class TransformHtmlTests(unittest.TestCase):
    def transform(self, html):
        transformed = transform_html(html.encode("utf-8"), "https://example.test/")
        return BeautifulSoup(transformed, "html.parser")

    def test_sets_default_script_mime_without_rewriting_explicit_types(self):
        soup = self.transform(
            """
            <html><head>
              <script>window.legacy = true;</script>
              <script type="application/javascript; charset=utf-8">window.alsoLegacy = true;</script>
              <script type="module">import './modern.js';</script>
              <script type="application/json">{}</script>
            </head><body></body></html>
            """
        )

        scripts = soup.find_all("script")
        self.assertEqual(scripts[0]["type"], "text/javascript")
        self.assertEqual(scripts[1]["type"], "application/javascript; charset=utf-8")
        self.assertEqual(scripts[2]["type"], "module")
        self.assertEqual(scripts[3]["type"], "application/json")

    def test_preserves_inline_styles_and_declares_style_mime_type(self):
        soup = self.transform(
            '<html><head><style>.card { color: red; }</style></head><body></body></html>'
        )

        self.assertEqual(soup.style["type"], "text/css")
        self.assertIn(".card { color: red; }", soup.style.string)

    def test_keeps_external_stylesheets_and_rewrites_their_urls(self):
        soup = self.transform(
            '<html><head><link rel="stylesheet" href="/assets/site.css"></head>'
            '<body></body></html>'
        )

        stylesheet = soup.find("link", rel="stylesheet")
        self.assertIsNotNone(stylesheet)
        self.assertEqual(
            stylesheet["href"],
            "http://example.test/assets/site.css",
        )

    def test_password_demo_gets_focus_fallback_without_changing_input(self):
        soup = self.transform(
            """
            <html><head></head><body>
              <form data-legacy-psp-demo="password-focus">
                <input id="password" type="password" name="password" placeholder="secret">
              </form>
            </body></html>
            """
        )

        password = soup.find("input", id="password")
        self.assertEqual(password["type"], "password")
        self.assertEqual(password["name"], "password")
        self.assertEqual(password["placeholder"], "secret")
        self.assertFalse(password.has_attr("disabled"))
        self.assertFalse(password.has_attr("readonly"))

        fallback = soup.find_all("style")[-1].string
        self.assertIn("body::before", fallback)
        self.assertIn('input[type="password"]', fallback)
        self.assertIn("display: none;", fallback)

    def test_password_fallback_is_not_added_to_unmarked_forms(self):
        soup = self.transform(
            """
            <html><head></head><body>
              <form><input type="password" name="password"></form>
            </body></html>
            """
        )

        fallback = soup.find_all("style")[-1].string
        self.assertNotIn("body::before", fallback)
        self.assertNotIn('input[type="password"]', fallback)

    def test_demo_form_keeps_password_masking_and_legacy_submit_handler(self):
        index_html = Path(__file__).resolve().parents[1] / "index.html"
        transformed = transform_html(
            index_html.read_bytes(),
            "https://example.test/index.html",
        )
        soup = BeautifulSoup(transformed, "html.parser")

        password = soup.find("input", id="password")
        self.assertEqual(password["type"], "password")
        self.assertEqual(password["name"], "password")

        scripts = "\n".join(script.get_text() for script in soup.find_all("script"))
        self.assertIn("attachEvent", scripts)
        self.assertIn("addEventListener", scripts)

        fallback = soup.find_all("style")[-1].string
        self.assertIn("body::before", fallback)


if __name__ == "__main__":
    unittest.main()
