"""Resolve links as served under the GitHub Pages project path."""
from functools import lru_cache
from urllib.parse import unquote, urljoin, urlsplit

from bs4 import BeautifulSoup

BASE = "/future"
ORIGIN = "https://mengliang10.github.io"


@lru_cache(maxsize=None)
def html_anchors(path):
    soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
    return {tag["id"] for tag in soup.select("[id]")} | {
        tag["name"] for tag in soup.select("a[name]")
    }


def resolve_link(root, page, href):
    """Return (kind, published path, error) for one rendered reference."""
    absolute = urlsplit(urljoin(ORIGIN + page, href))
    if absolute.scheme not in ("http", "https"):
        return "other", href, None
    if absolute.netloc.lower() != urlsplit(ORIGIN).netloc:
        return "external", href, None
    path = unquote(absolute.path)
    if path != BASE and not path.startswith(BASE + "/"):
        if urlsplit(href).netloc:
            return "external", href, None
        return "internal", path, "Path outside the published project"

    target = (root / path[len(BASE):].lstrip("/")).resolve()
    if not target.is_relative_to(root.resolve()):
        return "internal", path, "Path outside the build"
    if target.is_dir():
        target = target / "index.html"
    if not target.is_file():
        return "internal", path, "Missing page or asset"
    if target.name == "index.html":
        directory = target.parent.relative_to(root.resolve())
        path = BASE + "/" if not directory.parts else f"{BASE}/{directory.as_posix()}/"
    fragment = unquote(absolute.fragment).split(":~:text=", 1)[0]
    if (target.suffix == ".html" and fragment and fragment.lower() != "top"
            and not (path.startswith(BASE + "/presentations/") and fragment.startswith("/"))
            and fragment not in html_anchors(target)):
        return "internal", path, "Missing HTML anchor"
    return "internal", path, None
