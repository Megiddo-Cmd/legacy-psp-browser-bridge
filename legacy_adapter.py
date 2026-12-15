from bs4 import BeautifulSoup, Doctype
from urllib.parse import urljoin

PASSWORD_DEMO_ATTRIBUTE = "data-legacy-psp-demo"
PASSWORD_DEMO_VALUE = "password-focus"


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
    for script in soup.find_all("script"):
        # MIME 형식이 없는 클래식 스크립트에만 레거시 브라우저용 기본값을 지정합니다.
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

    # 기본 스타일은 최신 CSS 기능 없이도 읽을 수 있도록 최소한으로 구성합니다.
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

    # 데모 폼에서만 레거시 브라우저의 고정 가상 요소가 입력을 가리는 문제를 피합니다.
    password_demo = soup.find(
        "form",
        attrs={PASSWORD_DEMO_ATTRIBUTE: PASSWORD_DEMO_VALUE},
    )
    if password_demo:
        style.string += """
        html, body {
            display: block;
            height: auto;
            min-height: 0;
            background: #fff;
            color: #000;
        }

        body::before {
            display: none;
        }

        .wrapper {
            position: static;
            width: auto;
            max-width: none;
            padding: 8px;
        }

        .card {
            border-radius: 0;
            box-shadow: none;
            padding: 12px;
        }

        input[type="email"],
        input[type="password"] {
            display: block;
            position: static;
            width: 100%;
            box-sizing: border-box;
            border: 1px solid #666;
            border-radius: 0;
            padding: 8px;
            background: #fff;
            color: #000;
            font-family: sans-serif;
            font-size: 16px;
        }
        """

    if soup.head:
        soup.head.append(style)

    return str(soup).encode("utf-8", errors="replace")