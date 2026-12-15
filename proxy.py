from http.server import HTTPServer, BaseHTTPRequestHandler
from ipaddress import ip_address
import os
import requests
from legacy_adapter import transform_html


def configured_host():
    host = os.environ.get("PROXY_HOST", "127.0.0.1")
    address = ip_address(host)
    if address.is_unspecified or address.is_multicast or not (
        address.is_private or address.is_loopback or address.is_link_local
    ):
        raise ValueError("PROXY_HOST must be a localhost or private-network IP address")
    return str(address)


HOST = configured_host()
PORT = 8888

class ProxyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        target = self.path

        try:
            if target.startswith("http://"):
                upstream_url = target.replace("http://", "https://", 1)
            else:
                upstream_url = target

            response = requests.get(
                upstream_url,
                headers={
                    "User-Agent": "Mozilla/5.0 Legacy PSP Browser Bridge/1.0",
                    "Accept": "text/html,application/xhtml+xml,*/*",
                },
                timeout=15,
                verify=True,
                allow_redirects=True
            )

            content_type = response.headers.get("Content-Type", "text/html")
            body = response.content

            if "text/html" in content_type:
                body = transform_html(body, response.url)

            self.send_response(response.status_code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        except Exception as error:
            print(f"[ERROR] GET failed ({type(error).__name__})")
            try:
                self.send_response(502)
                self.end_headers()
                self.wfile.write(b"Proxy error")
            except Exception:
                pass

    def do_POST(self):
        # Read the POST body
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)

        # Forward upstream as POST
        target = self.path
        if target.startswith("http://"):
            upstream_url = target.replace("http://", "https://", 1)
        else:
            upstream_url = target

        try:
            response = requests.post(
                upstream_url,
                data=body,
                headers={
                    "User-Agent": "Mozilla/5.0 Legacy PSP Browser Bridge/1.0",
                    "Content-Type": self.headers.get("Content-Type", "application/x-www-form-urlencoded"),
                },
                timeout=15,
                verify=True,
                allow_redirects=True
            )

            content_type = response.headers.get("Content-Type", "text/html")
            resp_body = response.content

            if "text/html" in content_type:
                resp_body = transform_html(resp_body, response.url)

            self.send_response(response.status_code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(resp_body)))
            self.end_headers()
            self.wfile.write(resp_body)

        except Exception as error:
            print(f"[ERROR] POST failed ({type(error).__name__})")
            try:
                self.send_response(502)
                self.end_headers()
                self.wfile.write(b"Proxy error")
            except Exception:
                pass

    def log_message(self, format, *args):
        pass

def main():
    server = HTTPServer((HOST, PORT), ProxyHandler)
    server.serve_forever()

if __name__ == "__main__":
    main()