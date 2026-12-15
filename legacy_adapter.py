
from bs4 import BeautifulSoup, Doctype
from urllib.parse import urljoin, urlsplit


def transform_html(html_bytes, base_url):
    # HTML 파싱
    soup = BeautifulSoup(html_bytes, "html.parser")

    # --------------------------------------------------
    # 1. Remove unsupported HTML5 elements
    # --------------------------------------------------
    unsupported_tags = [
        "video",
        "audio",
        "canvas",
        "svg",
        "noscript"
    ]

    for tag in soup.find_all(unsupported_tags):
        tag.decompose()

    # --------------------------------------------------
    # 2. Replace DOCTYPE with HTML 4.01 Transitional
    # --------------------------------------------------
    html4_doctype = Doctype(
        'HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN" '
        '"http://www.w3.org/TR/html4/loose.dtd"'
    )

    if soup.contents and isinstance(soup.contents[0], Doctype):
        soup.contents[0].replace_with(html4_doctype)
    else:
        soup.insert(0, html4_doctype)

    # --------------------------------------------------
    # 3. Remove unsupported iframe attributes
    # --------------------------------------------------
    iframe_attrs = [
        "sandbox",
        "srcdoc",
        "loading",
        "allow",
        "allowfullscreen"
    ]

    for iframe in soup.find_all("iframe"):
        for attr in iframe_attrs:
            iframe.attrs.pop(attr, None)

    # --------------------------------------------------
    # 4. Remove external stylesheets
    # --------------------------------------------------
    for tag in soup.find_all("link"):
        rel = tag.get("rel", [])

        if isinstance(rel, str):
            rel = rel.split()

        if "stylesheet" in [item.lower() for item in rel]:
            tag.decompose()

    # --------------------------------------------------
    # 5. Convert password inputs to text
    # --------------------------------------------------
    for tag in soup.find_all("input"):
        if tag.get("type", "").lower() == "password":
            tag["type"] = "text"

    # --------------------------------------------------
    # 6. Normalize script and style types
    # --------------------------------------------------
    for script in soup.find_all("script"):
        if not script.has_attr("type"):
            script["type"] = "text/javascript"

    for style_tag in soup.find_all("style"):
        if not style_tag.has_attr("type"):
            style_tag["type"] = "text/css"

    # --------------------------------------------------
    # 7. Remove modern metadata
    # --------------------------------------------------
    for tag in soup.find_all("meta"):
        name = tag.get("name", "").lower()

        if name in ("viewport", "theme-color"):
            tag.decompose()

    # --------------------------------------------------
    # 8. Rewrite URLs
    # --------------------------------------------------
    url_attributes = ["href", "src", "action"]

    for tag in soup.find_all(True):
        for attr in url_attributes:
            value = tag.get(attr)

            if not isinstance(value, str) or not value.strip():
                continue

            value = value.strip()

            # Preserve special URL schemes and fragments
            if value.startswith((
                "#",
                "javascript:",
                "mailto:",
                "tel:",
                "data:",
                "blob:"
            )):
                continue

            # Resolve relative URLs
            absolute_url = urljoin(base_url, value)

            try:
                parsed = urlsplit(absolute_url)

                # Convert HTTPS to HTTP proxy URL
                if parsed.scheme.lower() == "https":
                    tag[attr] = "http://" + absolute_url[8:]

                elif parsed.scheme.lower() == "http":
                    tag[attr] = absolute_url

            except ValueError:
                continue

    # --------------------------------------------------
    # 9. Add legacy-compatible styling
    # --------------------------------------------------
    legacy_css = """
        body {
            font-family: Arial, sans-serif;
            font-size: 14px;
            margin: 4px;
        }

        img {
            max-width: 450px;
            height: auto;
        }

        a {
            color: #0000ff;
        }

        table {
            border-collapse: collapse;
        }
    """

    if soup.head is None:
        head = soup.new_tag("head")

        if soup.html:
            soup.html.insert(0, head)
        else:
            html_tag = soup.new_tag("html")
            html_tag.append(head)

            if soup.body:
                body = soup.body.extract()
                html_tag.append(body)

            soup.append(html_tag)

    style_tag = soup.new_tag("style")
    style_tag["type"] = "text/css"
    style_tag.string = legacy_css

    soup.head.append(style_tag)

    # --------------------------------------------------
    # 10. Return UTF-8 HTML
    # --------------------------------------------------
    return soup.encode("utf-8", formatter="html")
