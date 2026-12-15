# Legacy PSP Browser Bridge
### Bridging a 2004 PSP to the Modern Web Through an Intentional TLS Downgrade Proxy

A lightweight HTTP-to-HTTPS compatibility proxy that allows a Sony PSP to access modern HTTPS websites it cannot reach directly due to its outdated SSL/TLS stack. Built as a personal security research project to demonstrate TLS downgrade mechanics and cleartext credential exposure.

---

## What This Is

The PSP supports SSL 3.0 and TLS 1.0 with cipher suites (RC4, 3DES) that are prohibited by modern servers. It cannot complete a TLS handshake with any site requiring TLS 1.2 or higher, which is essentially every major website today.

This proxy sits between the PSP and the internet:

```
PSP  ──  HTTP  ──►  Proxy  ──  HTTPS  ──►  Website
```

The PSP sends plain HTTP to the proxy. The proxy establishes an HTTPS connection upstream, retrieves the content, adapts the HTML for NetFront, and returns it over HTTP. The PSP-to-proxy segment is unencrypted, so credentials can be observed on that local network segment; the proxy forwards POST data to the upstream site and does not print request URLs or POST bodies. Error logs include only the failed method and exception type.

---

## Files

| File | Description |
|---|---|
| `proxy.py` | Main proxy with HTML transformation via the legacy adapter |
| `proxy_without_adapter.py` | Bare downgrade proxy, no HTML transformation |
| `legacy_adapter.py` | Rewrites HTTPS URLs to HTTP and applies conservative HTML/CSS compatibility fallbacks |
| `index.html` | Test login page deployed to GitHub Pages for credential capture demo |
| `requirements.txt` | Python dependencies |

---

## Setup

```bash
pip install -r requirements.txt
python3 proxy.py
```

By default, the proxy binds to `127.0.0.1:8888` and accepts connections only from the same machine. To use it from a PSP on your home LAN, set `PROXY_HOST` to the machine's private LAN IP before starting the proxy (for example, `PROXY_HOST=192.168.1.20 python3 proxy.py`). Public and unspecified addresses are rejected.

On the PSP: **Network Settings → Infrastructure → your network → Proxy Server → your machine's private LAN IP, port 8888**

---

## What Works

Sites that are mostly static HTML render acceptably on the PSP through the proxy:

- CNN Lite, NPR Text, CBC Lite
- Hacker News, Lobsters, Skimfeed
- Wikipedia Mobile
- RFC Editor
- GNU FTP
- Human Rights Watch
- WUKY Text

JavaScript-heavy sites do not render. NetFront predates HTML5, CSS3, and modern JS frameworks entirely.

The adapter supplies a default MIME type only when a classic script has none and keeps explicitly typed scripts unchanged; it does not transpile JavaScript modules or modern syntax. The controlled demo page includes an event-handler fallback for browsers without `addEventListener`. Inline and external stylesheets are retained, and relative stylesheet URLs are rewritten through the proxy; unsupported modern CSS rules are still ignored by the legacy browser. A basic legacy-safe fallback is appended. The password-focus layout fallback is limited to the controlled demo form marked `data-legacy-psp-demo="password-focus"` and retains the masked `type="password"` input.

---

## Security Note

This project demonstrates that the proxy topology is architecturally identical to an SSL stripping attack. The difference is intent: the PSP is a legacy client that cannot use modern HTTPS regardless, and the proxy is trusted and configured deliberately. The credential capture demonstration uses a controlled test page. Do not route authenticated sessions through this proxy.

---

## Full Writeup

[Dead Protocol Walking (PDF)](Dead%20Protocol%20Walking.docx) — covers PSP TLS history, NetFront limitations, proxy architecture, test results, Wireshark analysis, and security implications.

## License

This project is licensed under the [MIT License](./LICENSE).
