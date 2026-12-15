from bs4 import BeautifulSoup, Doctype
from urllib.parse import urljoin


def transform_html(html_bytes, base_url):
    soup = BeautifulSoup(html_bytes, "html.parser")

    # Remove elements the legacy client cannot handle
    for tag in soup.find_all([
        "video",
        "audio",
        "canvas",
        "svg",
        "noscript"
    ]):
        tag.decompose()

    html4_doctype = Doctype('HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN" "http://w3.org"')
    for item in soup.contents:
        if isinstance(item, Doctype):
            item.replace_with(html4_doctype)
            break

    iframe_attrs = ["sandbox", "srcdoc", "loading", "allow", "allowfullscreen"]
    for iframe in soup.find_all("iframe"):
        for attr in iframe_attrs:
            if iframe.has_attr(attr):
                del iframe[attr]
    # Remove external stylesheets
    # Inline styles are kept
    for tag in soup.find_all("link", rel="stylesheet"):
        tag.decompose()
    
    for tag in soup.find_all("input", type="password"):
        tag["type"] = "text"

    for script in soup.find_all("script"):
        if not script.has_attr("type"):
            script["type"] = "text/javascript"

    for style in soup.find_all("style"):
        if not style.has_attr("type"):
            style["type"] = "text/css"

    # Remove modern metadata that may cause compatibility issues
    for tag in soup.find_all("meta"):
        name = tag.get("name", "").lower()

        if name in ["viewport", "theme-color"]:
            tag.decompose()

    # Rewrite URLs
    for tag in soup.find_all(True):
        for attr in ["href", "src", "action"]:
            value = tag.get(attr)

            if not value:
                continue

            # Resolve relative URLs
            absolute_url = urljoin(base_url, value)

            # Force HTTPS resources through the HTTP proxy
            if absolute_url.startswith("https://"):
                tag[attr] = absolute_url.replace(
                    "https://",
                    "http://",
                    1
                )

            elif absolute_url.startswith("http://"):
                tag[attr] = absolute_url

            # Leave things such as:
            # #anchor
            # mailto:
            # javascript:
            # untouched

    # Add minimal legacy-compatible styling
    style = soup.new_tag("style")
    style.string = """
        body {
            font-family: sans-serif;
            font-size: 14px;
            margin: 4px;
        }

        img {
            max-width: 450px;
        }

        a {
            color: #00f;
        }
    """

    if soup.head:
        soup.head.append(style)

    return str(soup).encode("utf-8", errors="replace")