from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
import posixpath
from collections import Counter
from html import escape as html_escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_LABEL_RE = re.compile(r"(archive|all\s*posts?)", re.IGNORECASE)
ARCHIVE_PATH_HINTS = ("/archive", "/archives", "/all-posts")
CHINESE_ARCHIVE_HINTS = ("归档", "全部文章", "所有文章", "文章归档", "查看全部", "更多文章")
EXPECTED_NAV_LINKS = {
    "首页": "/",
    "博客": "/blog/",
    "关于": "/about/",
    "近况": "/now/",
    "项目": "/projects/",
    "链接": "/links/",
}
GOOGLE_ANALYTICS_ID = "G-WRGQE6EWMX"
GOOGLE_ANALYTICS_SRC = f"https://www.googletagmanager.com/gtag/js?id={GOOGLE_ANALYTICS_ID}"
LEGACY_BLOG_PATH = "/posts/"
KNOWN_WORDPRESS_ID = "1055"
KNOWN_WORDPRESS_REDIRECT = "/blog/2020/07/买了把有点贵的人体工学椅-herman-miller-aeron/"
KNOWN_WORDPRESS_PAGE_ID = "1371"
KNOWN_WORDPRESS_PAGE_REDIRECT = "/about/"
KNOWN_WORDPRESS_ATTACHMENT_ID = "775"
KNOWN_WORDPRESS_ATTACHMENT_REDIRECT = "/blog/2019/02/读书笔记富能仁传/"
TOP_LEVEL_PAGE_PATHS = ("/about/", "/links/", "/now/", "/projects/")
INTERNAL_HOSTS = {"diff.im", "www.diff.im"}
SITE_URL = "https://diff.im"
# Hugo language key -> (<html lang> / hreflang code, URL prefix of that language)
SITE_LANGUAGES = {
    "zh-cn": ("zh-CN", "/"),
    "en": ("en", "/en/"),
    "ko": ("ko", "/ko/"),
    "de": ("de", "/de/"),
    "fr": ("fr", "/fr/"),
}
NEW_LANGUAGES = ("ko", "de", "fr")
# Rollout stage of the committed hugo.yaml. Stage 1 ships ko/de/fr configured but
# listed in `disableLanguages`; stage 3 activates them by deleting that list and
# setting this tuple to () (see the stage-3 patch). Tests on the committed config
# assert whichever state this declares.
COMMITTED_DISABLED_LANGUAGES = ()
# Test-only config override that enables every configured language (the stage-3
# state), merged after hugo.yaml: `hugo --config hugo.yaml,<this file>`.
ALL_LANGUAGES_CONFIG = ROOT / "tests" / "fixtures" / "hugo.all-languages.yaml"
HREFLANG_HOMES = {code: prefix for code, prefix in SITE_LANGUAGES.values()}
VALID_HREFLANGS = set(HREFLANG_HOMES) | {"x-default"}
I18N_DIR = ROOT / "i18n"
# i18n file per language key (zh-cn uses the zh-CN.yaml file name; Hugo matches it case-insensitively).
I18N_FILES = {
    "zh-cn": I18N_DIR / "zh-CN.yaml",
    "en": I18N_DIR / "en.yaml",
    "ko": I18N_DIR / "ko.yaml",
    "de": I18N_DIR / "de.yaml",
    "fr": I18N_DIR / "fr.yaml",
}
# Fixture content with ko/de/fr translations. It lives outside content/ (a sync product)
# so these tests pass whether or not the real content has translations yet.
FIXTURE_CONTENT_DIR = ROOT / "tests" / "fixtures" / "l10n_content"
# Known exception: a pre-existing route collision. "简单 - 2011-10-18.md" and
# "简单 - 2011-10-24.md" both render to this zh URL. No other page in any language
# may share a permalink.
KNOWN_SHARED_PERMALINKS = {f"{SITE_URL}/blog/2011/10/简单/"}
ZH_EN_SAMPLE_PATHS = (
    "/",
    "/blog/",
    "/about/",
    "/links/",
    "/now/",
    "/projects/",
    "/tags/life/",
    "/blog/2026/04/北美买房经验分享/",
    "/en/",
    "/en/blog/",
    "/en/about/",
    "/en/links/",
    "/en/now/",
    "/en/projects/",
    "/en/tags/life/",
    "/en/blog/2026/04/homebuying-tips-from-four-houses/",
    "/en/blog/2026/05/choose-money-or-passion/",
    "/404.html",
    "/en/404.html",
    "/index.xml",
    "/blog/index.xml",
    "/en/index.xml",
    "/en/blog/index.xml",
    "/sitemap.xml",
    "/zh-cn/sitemap.xml",
    "/en/sitemap.xml",
    "/robots.txt",
)
NON_HTML_LINK_EXTENSIONS = (
    ".avif",
    ".css",
    ".gif",
    ".ico",
    ".jpeg",
    ".jpg",
    ".js",
    ".pdf",
    ".png",
    ".svg",
    ".webp",
    ".xml",
    ".zip",
)


class AnchorParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.anchors: list[dict[str, str]] = []
        self._current_href: str | None = None
        self._current_label_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return

        attrs_map = {key: value or "" for key, value in attrs}
        self._current_href = attrs_map.get("href")
        self._current_label_parts = []
        for key in ("aria-label", "title"):
            if attrs_map.get(key):
                self._current_label_parts.append(attrs_map[key])

    def handle_data(self, data: str) -> None:
        if self._current_href is not None:
            self._current_label_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag != "a" or self._current_href is None:
            return

        label = " ".join(part.strip() for part in self._current_label_parts if part.strip())
        self.anchors.append({"href": self._current_href, "label": label})
        self._current_href = None
        self._current_label_parts = []


class CanonicalLinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.href: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "link":
            return

        attrs_map = {key: value or "" for key, value in attrs}
        if attrs_map.get("rel") == "canonical" and attrs_map.get("href"):
            self.href = attrs_map["href"]


class LanguageLinkParser(HTMLParser):
    """Collects <html lang>, canonical, hreflang alternates and language-switcher links."""

    def __init__(self) -> None:
        super().__init__()
        self.html_lang: str | None = None
        self.canonical: str | None = None
        self.alternates: list[tuple[str, str]] = []
        self.switcher: list[tuple[str, str]] = []
        self.has_meta_refresh = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_map = {key: value or "" for key, value in attrs}
        if tag == "html":
            self.html_lang = attrs_map.get("lang")
        elif tag == "meta" and attrs_map.get("http-equiv") == "refresh":
            self.has_meta_refresh = True
        elif tag == "link" and attrs_map.get("rel") == "canonical":
            self.canonical = attrs_map.get("href")
        elif tag == "link" and attrs_map.get("rel") == "alternate" and attrs_map.get("hreflang"):
            self.alternates.append((attrs_map["hreflang"], attrs_map.get("href", "")))
        elif tag == "a" and "lang-item" in attrs_map.get("class", "").split():
            self.switcher.append((attrs_map.get("hreflang", ""), attrs_map.get("href", "")))


def language_links(page: Path) -> LanguageLinkParser:
    parser = LanguageLinkParser()
    parser.feed(page.read_text(encoding="utf-8"))
    return parser


def url_path(href: str) -> str:
    """Decoded path of an absolute or root-relative URL."""
    return unquote(urlparse(href).path)


def output_file_for_path(output_dir: Path, path: str) -> Path:
    path = unquote(path)
    if path == "/":
        return output_dir / "index.html"
    if path.endswith((".html", ".xml", ".txt")):
        return output_dir / path.lstrip("/")
    return output_dir / path.lstrip("/") / "index.html"


def internal_html_target(output_dir: Path, source_page: Path, href: str) -> Path | None:
    href = href.strip()
    if not href or href.startswith(("#", "?")):
        return None

    parsed = urlparse(href)
    scheme = parsed.scheme.lower()
    if scheme in {"mailto", "tel", "javascript", "data"}:
        return None
    if scheme and scheme not in {"http", "https"}:
        return None
    if parsed.netloc and parsed.netloc not in INTERNAL_HOSTS:
        return None

    path = unquote(parsed.path)
    if not path or path.endswith(NON_HTML_LINK_EXTENSIONS):
        return None

    if path.startswith("/"):
        site_path = posixpath.normpath(path)
    else:
        source_parent = source_page.parent.relative_to(output_dir).as_posix()
        source_dir = "/" if source_parent == "." else f"/{source_parent}"
        site_path = posixpath.normpath(posixpath.join(source_dir, path))

    if not site_path.startswith("/"):
        site_path = f"/{site_path}"
    if site_path == "/":
        return output_dir / "index.html"
    if site_path.endswith(".html"):
        return output_dir / site_path.lstrip("/")
    return output_dir / site_path.lstrip("/") / "index.html"


def hugo_binary() -> str:
    hugo_bin = shutil.which("hugo")
    if hugo_bin is None:
        raise unittest.SkipTest("hugo is required for rendered site tests")
    return hugo_bin


def config_args(all_languages: bool) -> list[str]:
    if not all_languages:
        return []
    return ["--config", f"{ROOT / 'hugo.yaml'},{ALL_LANGUAGES_CONFIG}"]


def build_site(destination: Path, content_dir: Path | None = None, all_languages: bool = False) -> str:
    """Renders the site like CI does (without --minify) and returns Hugo's log output.

    all_languages=True builds with every configured language enabled (stage-3 state).
    """
    command = [hugo_binary(), "--destination", str(destination), "--printI18nWarnings", "--printPathWarnings"]
    command += config_args(all_languages)
    if content_dir is not None:
        command += ["--contentDir", str(content_dir)]
    result = subprocess.run(command, cwd=ROOT, check=True, capture_output=True, text=True)
    return result.stdout + result.stderr


def published_content(content_dir: Path | None = None, all_languages: bool = False) -> list[dict[str, str]]:
    """Every page a production build publishes (not draft, future or expired), all enabled languages."""
    env = os.environ.copy()
    if content_dir is not None:
        env["HUGO_CONTENTDIR"] = str(content_dir)
    result = subprocess.run(
        [hugo_binary(), "list", "published", *config_args(all_languages)],
        cwd=ROOT,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    return list(csv.DictReader(io.StringIO(result.stdout)))


def published_permalinks(content_dir: Path | None = None, all_languages: bool = False) -> list[str]:
    return [unquote(row["permalink"]) for row in published_content(content_dir, all_languages)]


def committed_disabled_languages() -> list[str]:
    """The `disableLanguages` list in the committed hugo.yaml (block or flow style)."""
    config = (ROOT / "hugo.yaml").read_text(encoding="utf-8")
    match = re.search(r"^disableLanguages:[ \t]*(\[[^\]]*\])?[ \t]*\n((?:[ \t]+-[^\n]*\n)*)", config, re.M)
    if not match:
        return []
    if match.group(1):
        return [item.strip().strip("'\"") for item in match.group(1).strip("[]").split(",") if item.strip()]
    return [line.strip()[1:].strip().strip("'\"") for line in match.group(2).splitlines() if line.strip()]


def tree_files(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob("*") if path.is_file()}


def duplicate_permalinks(permalinks: list[str]) -> set[str]:
    return {permalink for permalink, count in Counter(permalinks).items() if count > 1}


def read_i18n_keys(path: Path) -> dict[str, set[str]]:
    """Top-level keys of a flat Hugo i18n YAML file, mapped to their nested (plural form) keys."""
    keys: dict[str, set[str]] = {}
    current: str | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        top_level = re.match(r"^([A-Za-z0-9_]+):(.*)$", line)
        if top_level:
            current = top_level.group(1)
            keys[current] = set()
            continue
        nested = re.match(r"^\s+([A-Za-z]+):", line)
        if nested and current:
            keys[current].add(nested.group(1))
    return keys


class LanguageLinkAssertions:
    """Checks shared by the real-content build and the fixture builds."""

    output_dir: Path

    def html_pages(self) -> list[Path]:
        return sorted(self.output_dir.rglob("*.html"))

    def page_for(self, path: str) -> Path:
        page = output_file_for_path(self.output_dir, path)
        self.assertTrue(page.exists(), f"Expected rendered page for {path}")
        return page

    def assert_switcher_matches_alternates(self) -> None:
        """Every switcher entry points at an advertised translation, or at that language's home when none exists."""
        failures: list[str] = []
        for page in self.html_pages():
            links = language_links(page)
            if not links.switcher:
                continue
            relative_page = page.relative_to(self.output_dir)
            alternates = {code: url_path(href) for code, href in links.alternates if code != "x-default"}
            for code, href in links.switcher:
                path = url_path(href)
                if code not in HREFLANG_HOMES:
                    failures.append(f"{relative_page}: invalid switcher hreflang {code!r}")
                    continue
                expected = alternates.get(code, HREFLANG_HOMES[code])
                if path != expected:
                    failures.append(f"{relative_page}: switcher {code} -> {path}, expected {expected}")
                if not output_file_for_path(self.output_dir, path).exists():
                    failures.append(f"{relative_page}: switcher {code} -> {path} does not exist")
        self.assertFalse(failures, "Language switcher links are wrong:\n" + "\n".join(failures[:30]))

    def assert_hreflang_is_self_referencing_and_reciprocal(self) -> None:
        by_canonical: dict[str, LanguageLinkParser] = {}
        for page in self.html_pages():
            links = language_links(page)
            if links.has_meta_refresh or not links.canonical or not links.alternates:
                continue
            by_canonical.setdefault(url_path(links.canonical), links)

        failures: list[str] = []
        known_shared_paths = {url_path(url) for url in KNOWN_SHARED_PERMALINKS}
        for canonical, links in by_canonical.items():
            codes = [code for code, _ in links.alternates]
            invalid = set(codes) - VALID_HREFLANGS
            if invalid:
                failures.append(f"{canonical}: invalid hreflang codes {sorted(invalid)}")
            if codes.count("x-default") != 1:
                failures.append(f"{canonical}: expected exactly one x-default, got {codes.count('x-default')}")
            alternates = {code: url_path(href) for code, href in links.alternates if code != "x-default"}
            if canonical not in alternates.values():
                failures.append(f"{canonical}: hreflang set does not include the page itself")
            if canonical in known_shared_paths:
                continue
            for code, target in alternates.items():
                if target == canonical or target in known_shared_paths:
                    continue
                target_links = by_canonical.get(target)
                if target_links is None:
                    failures.append(f"{canonical}: hreflang {code} -> {target} is not a rendered page")
                    continue
                back = {url_path(href) for c, href in target_links.alternates if c != "x-default"}
                if canonical not in back:
                    failures.append(f"{canonical}: hreflang {code} -> {target} does not link back")
        self.assertFalse(failures, "hreflang annotations are not consistent:\n" + "\n".join(failures[:30]))

    def assert_internal_links_resolve(self) -> None:
        failures: list[str] = []
        for page in self.html_pages():
            html = page.read_text(encoding="utf-8")
            if 'http-equiv="refresh"' in html:
                continue
            parser = AnchorParser()
            parser.feed(html)
            for anchor in parser.anchors:
                target = internal_html_target(self.output_dir, page, anchor["href"])
                if target and not target.exists():
                    failures.append(f"{page.relative_to(self.output_dir)}: {anchor['href']}")
        self.assertFalse(failures, "Internal links point at missing pages:\n" + "\n".join(failures[:30]))


def normalize_href(href: str) -> str:
    parsed = urlparse(href)
    path = parsed.path or href
    if not path.startswith("/"):
        path = f"/{path.lstrip('./')}"
    if path != "/" and not path.endswith("/") and not path.endswith(".html"):
        path = f"{path}/"
    return path


def is_archive_label(label: str) -> bool:
    return bool(ARCHIVE_LABEL_RE.search(label)) or any(token in label for token in CHINESE_ARCHIVE_HINTS)


def is_archive_href(href: str) -> bool:
    path = normalize_href(href)
    return path.endswith("/blog/") or any(hint in path for hint in ARCHIVE_PATH_HINTS)


PREBUILT_OUTPUT_ENV = "RENDERED_SITE_DIR"


def unminified_output_only(test):
    """Marks a check that matches template source text (quoted attributes, inline JS).

    `hugo --minify` rewrites exactly that text, so these checks run on the unminified
    build in the CI Test step and are skipped when RENDERED_SITE_DIR points at the
    minified deploy directory. Everything else in RenderedSiteTests runs on it.
    """
    return unittest.skipIf(
        bool(os.environ.get(PREBUILT_OUTPUT_ENV)),
        "string-level check of unminified output; covered by the CI Test step build",
    )(test)


HTML_DOCTYPE_RE = re.compile(r"<!doctype html", re.IGNORECASE)
HTML_OPEN_RE = re.compile(r"<html[\s>]", re.IGNORECASE)
HTML_CLOSE_RE = re.compile(r"</html>", re.IGNORECASE)


def incomplete_html_reason(text: str) -> str | None:
    """Why `text` is not exactly one complete HTML document (spliced or truncated), else None."""
    stripped = text.strip()
    if not HTML_DOCTYPE_RE.match(stripped):
        return "does not start with <!doctype html>"
    for label, pattern in (("<!doctype html", HTML_DOCTYPE_RE), ("<html>", HTML_OPEN_RE), ("</html>", HTML_CLOSE_RE)):
        count = len(pattern.findall(stripped))
        if count != 1:
            return f"{count} x {label}"
    if not stripped.lower().endswith("</html>"):
        return "does not end with </html>"
    return None


class RenderedSiteTests(LanguageLinkAssertions, unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        hugo_bin = shutil.which("hugo")
        if hugo_bin is None:
            raise unittest.SkipTest("hugo is required for rendered site tests")

        # CI sets RENDERED_SITE_DIR=public after `hugo --minify`, so the exact
        # directory that gets deployed is checked, not only a separate test build.
        prebuilt = os.environ.get(PREBUILT_OUTPUT_ENV)
        if prebuilt:
            cls._tempdir = None
            cls.output_dir = Path(prebuilt).resolve()
            if not (cls.output_dir / "index.html").is_file():
                raise AssertionError(f"RENDERED_SITE_DIR has no index.html: {cls.output_dir}")
        else:
            cls._tempdir = tempfile.TemporaryDirectory()
            cls.output_dir = Path(cls._tempdir.name)
            subprocess.run(
                [hugo_bin, "--quiet", "--destination", str(cls.output_dir)],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )
        cls.base_path = urlparse("https://diffw.github.io/blog_zh/").path.rstrip("/")
        cls.homepage_html = (cls.output_dir / "index.html").read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls) -> None:
        if cls._tempdir is not None:
            cls._tempdir.cleanup()

    def find_archive_affordance(self) -> dict[str, str]:
        parser = AnchorParser()
        parser.feed(self.homepage_html)
        candidates = [
            anchor
            for anchor in parser.anchors
            if anchor["href"] and is_archive_href(anchor["href"]) and is_archive_label(anchor["label"])
        ]
        self.assertTrue(
            candidates,
            "Homepage should expose an archive/all-posts link with archive-oriented label text.",
        )
        return candidates[0]

    def parse_homepage_anchors(self) -> list[dict[str, str]]:
        parser = AnchorParser()
        parser.feed(self.homepage_html)
        return parser.anchors

    def rendered_page_for_href(self, href: str) -> Path:
        path = normalize_href(href)
        if self.base_path and path.startswith(f"{self.base_path}/"):
            path = path[len(self.base_path) :]
        elif self.base_path and path == f"{self.base_path}/":
            path = "/"
        if path == "/":
            return self.output_dir / "index.html"
        if path.endswith(".html"):
            return self.output_dir / path.lstrip("/")
        return self.output_dir / path.lstrip("/") / "index.html"

    def canonical_href_for_page(self, page: Path) -> str | None:
        parser = CanonicalLinkParser()
        parser.feed(page.read_text(encoding="utf-8"))
        return parser.href

    def site_relative_href(self, href: str) -> str:
        path = normalize_href(href)
        if self.base_path and path.startswith(f"{self.base_path}/"):
            return path[len(self.base_path) :]
        if self.base_path and path == f"{self.base_path}/":
            return "/"
        return path

    def internal_html_target_for_href(self, source_page: Path, href: str) -> Path | None:
        return internal_html_target(self.output_dir, source_page, href)

    def rss_item_links(self, rss_path: str) -> list[str]:
        tree = ET.parse(self.output_dir / rss_path)
        return [
            link.text or ""
            for link in tree.findall("./channel/item/link")
        ]

    def test_homepage_exposes_archive_or_all_posts_affordance(self) -> None:
        affordance = self.find_archive_affordance()
        rendered_page = self.rendered_page_for_href(affordance["href"])

        self.assertTrue(
            rendered_page.exists(),
            f"文章归档入口应当指向一个真实生成的页面: {affordance['href']}",
        )

    def test_homepage_navigation_exposes_expected_top_level_pages(self) -> None:
        anchors = self.parse_homepage_anchors()
        normalized = {anchor["label"]: self.site_relative_href(anchor["href"]) for anchor in anchors if anchor["href"]}

        for label, href in EXPECTED_NAV_LINKS.items():
            self.assertIn(label, normalized, f"顶部导航缺少入口: {label}")
            self.assertEqual(normalized[label], href)

            rendered_page = self.rendered_page_for_href(href)
            self.assertTrue(rendered_page.exists(), f"导航页面未生成: {label} -> {href}")

    def test_homepage_shows_projects_before_recent_posts(self) -> None:
        projects_idx = self.homepage_html.index("我的项目")
        posts_idx = self.homepage_html.index("最近文章")

        self.assertLess(projects_idx, posts_idx)
        self.assertIn("RXlingo", self.homepage_html)
        self.assertIn("把刷 X，变成学英语。", self.homepage_html)
        self.assertIn("https://rxlingo.com/", self.homepage_html)
        self.assertLess(self.homepage_html.index("RXlingo"), self.homepage_html.index("VibeCap - Screenshot for AI"))
        self.assertIn("VibeCap - Screenshot for AI", self.homepage_html)
        self.assertIn("Bible 2460 - Verse Clock", self.homepage_html)
        self.assertIn("截图、标注，然后直接粘贴到 AI。", self.homepage_html)
        self.assertIn("每一分钟，都有一句经文。", self.homepage_html)

    @unminified_output_only
    def test_projects_page_uses_app_project_list(self) -> None:
        projects_html = self.rendered_page_for_href("/projects/").read_text(encoding="utf-8")

        self.assertIn('class="project-list"', projects_html)
        self.assertIn("RXlingo", projects_html)
        self.assertIn("把刷 X，变成学英语。", projects_html)
        self.assertIn("https://rxlingo.com/", projects_html)
        self.assertLess(projects_html.index("RXlingo"), projects_html.index("VibeCap - Screenshot for AI"))
        self.assertIn("VibeCap - Screenshot for AI", projects_html)
        self.assertIn("Bible 2460 - Verse Clock", projects_html)
        self.assertIn("https://vibecap.dev/", projects_html)
        self.assertIn("https://bible2460.com/", projects_html)

    def test_rxlingo_localizes_on_english_pages(self) -> None:
        english_homepage_html = (self.output_dir / "en" / "index.html").read_text(encoding="utf-8")
        english_projects_html = self.rendered_page_for_href("/en/projects/").read_text(encoding="utf-8")

        for page_html in (english_homepage_html, english_projects_html):
            self.assertIn("RXlingo", page_html)
            self.assertIn("Learn English on X", page_html)
            self.assertIn("https://rxlingo.com/", page_html)
            self.assertNotIn("把刷 X，变成学英语。", page_html)

    def test_archive_or_all_posts_view_groups_posts_by_year(self) -> None:
        affordance = self.find_archive_affordance()
        archive_html = self.rendered_page_for_href(affordance["href"]).read_text(encoding="utf-8")
        years = [int(year) for year in re.findall(r"<h[1-6][^>]*>\s*(\d{4})\s*</h[1-6]>", archive_html)]

        self.assertGreaterEqual(
            len(set(years)),
            2,
            "归档页至少应渲染两个不同的年份标题。",
        )
        self.assertEqual(years, sorted(years, reverse=True), "Year headings should render in descending order.")

    def test_legacy_posts_paths_are_preserved_as_static_aliases(self) -> None:
        archive_page = self.rendered_page_for_href(LEGACY_BLOG_PATH)
        self.assertTrue(archive_page.exists(), "Legacy /posts/ archive path should still resolve after moving canonicals to /blog/.")
        archive_html = archive_page.read_text(encoding="utf-8")
        self.assertIn("https://diff.im/blog/", archive_html)

    def test_legacy_posts_redirect_targets_resolve(self) -> None:
        legacy_pages = sorted((self.output_dir / "posts").rglob("index.html"))
        self.assertTrue(legacy_pages, "Legacy /posts/ redirects should be rendered.")

        failures: list[str] = []
        for legacy_page in legacy_pages:
            canonical_href = self.canonical_href_for_page(legacy_page)
            if not canonical_href:
                failures.append(f"{legacy_page.relative_to(self.output_dir)} is missing a canonical redirect target")
                continue

            target = self.internal_html_target_for_href(legacy_page, canonical_href)
            if target is None:
                failures.append(f"{legacy_page.relative_to(self.output_dir)} points outside the site: {canonical_href}")
                continue

            if not target.exists():
                failures.append(
                    f"{legacy_page.relative_to(self.output_dir)} -> {canonical_href} -> {target.relative_to(self.output_dir)}"
                )

        self.assertFalse(
            failures,
            "Legacy /posts/ redirects point at missing pages:\n" + "\n".join(failures[:30]),
        )

    def test_recent_changed_article_aliases_resolve(self) -> None:
        aliases = [
            "/en/blog/2026/06/why-keep-kids-piano-lessons-without-talent/",
            "/blog/2026/04/ai时代再谈设计师-35-岁职业危机/",
            "/posts/2026/04/ai时代再谈设计师-35-岁职业危机/",
            "/blog/2016/08/淫乱/",
            "/posts/2016/08/淫乱/",
        ]

        failures: list[str] = []
        for alias in aliases:
            alias_page = self.rendered_page_for_href(alias)
            if not alias_page.exists():
                failures.append(f"{alias} did not render an alias page")
                continue

            canonical_href = self.canonical_href_for_page(alias_page)
            if not canonical_href:
                failures.append(f"{alias} is missing a canonical target")
                continue

            target = self.internal_html_target_for_href(alias_page, canonical_href)
            if target is None or not target.exists():
                failures.append(f"{alias} -> {canonical_href} did not resolve to a rendered page")

        self.assertFalse(
            failures,
            "Changed article aliases should resolve to existing article pages:\n" + "\n".join(failures),
        )

    def test_ga_404_legacy_path_redirects_resolve(self) -> None:
        with (ROOT / "data" / "legacy-path-redirects.csv").open("r", encoding="utf-8", newline="") as handle:
            redirects = list(csv.DictReader(handle))

        self.assertTrue(redirects, "GA-discovered legacy 404 redirects should be recorded.")

        failures: list[str] = []
        for row in redirects:
            legacy_path = row["legacy_path"]
            target_path = row["target_path"]
            legacy_page = self.rendered_page_for_href(legacy_path)
            if not legacy_page.exists():
                failures.append(f"{legacy_path} did not render a static redirect page")
                continue

            canonical_href = self.canonical_href_for_page(legacy_page)
            if not canonical_href:
                failures.append(f"{legacy_path} is missing a canonical target")
                continue

            canonical_path = normalize_href(unquote(urlparse(canonical_href).path))
            expected_path = normalize_href(target_path)
            if canonical_path != expected_path:
                failures.append(f"{legacy_path} -> {canonical_path}, expected {expected_path}")
                continue

            target = self.rendered_page_for_href(target_path)
            if not target.exists():
                failures.append(f"{legacy_path} target does not exist: {target_path}")

        self.assertFalse(
            failures,
            "GA-discovered legacy 404 redirects should resolve to existing pages:\n" + "\n".join(failures),
        )

    @unminified_output_only
    def test_google_analytics_is_present_on_every_rendered_html_page(self) -> None:
        html_pages = sorted(self.output_dir.rglob("*.html"))
        self.assertTrue(html_pages, "Rendered site should contain HTML pages.")

        for html_page in html_pages:
            html = html_page.read_text(encoding="utf-8")
            if '<meta http-equiv="refresh"' in html:
                continue

            self.assertIn(
                GOOGLE_ANALYTICS_SRC,
                html,
                f"Google Analytics script loader is missing from {html_page.relative_to(self.output_dir)}",
            )
            self.assertIn(
                f"gtag('config', '{GOOGLE_ANALYTICS_ID}')",
                html,
                f"Google Analytics config is missing from {html_page.relative_to(self.output_dir)}",
            )

    @unminified_output_only
    def test_custom_404_page_tracks_page_not_found_event(self) -> None:
        not_found_page = self.output_dir / "404.html"
        self.assertTrue(not_found_page.exists(), "GitHub Pages should receive a custom 404.html page.")

        html = not_found_page.read_text(encoding="utf-8")

        self.assertIn("页面不存在 / Page not found", html)
        self.assertIn(GOOGLE_ANALYTICS_SRC, html)
        self.assertIn(f"gtag('config', '{GOOGLE_ANALYTICS_ID}')", html)
        self.assertIn("gtag('event', 'page_not_found'", html)
        self.assertIn("document.addEventListener('DOMContentLoaded', adaptLanguageLinks)", html)
        self.assertIn("['/blog/', '/en/blog/', 'Blog']", html)
        self.assertIn("missing_path: path", html)
        self.assertIn("missing_url: window.location.href", html)
        self.assertIn("missing_path_bucket: bucketForPath()", html)
        self.assertIn("missing_extension: extensionForPath()", html)
        self.assertIn("not_found_reason: reasonFor404()", html)
        self.assertIn("page_referrer: referrer", html)
        self.assertIn("referrer_host: referrerHost", html)
        self.assertIn("referrer_path: referrerPath", html)
        self.assertIn("requested_lang: isEnglishPath ? 'en' : 'zh'", html)
        self.assertIn("referrer_type: referrerType", html)
        self.assertIn("legacy_query_type: queryTypeFor404()", html)
        self.assertIn("lang_pref_state: langPrefState()", html)
        self.assertIn("language_auto_redirect_candidate", html)
        self.assertIn("direct_404_template", html)
        self.assertIn("legacy_wordpress_query", html)
        self.assertIn('<meta name="robots" content="noindex,follow">', html)
        self.assertNotIn("https://diff.im/404.html", (self.output_dir / "sitemap.xml").read_text(encoding="utf-8"))

    @unminified_output_only
    def test_rendered_pages_include_canonical_links(self) -> None:
        html_pages = sorted(self.output_dir.rglob("*.html"))
        self.assertTrue(html_pages, "Rendered site should contain HTML pages.")

        for html_page in html_pages:
            html = html_page.read_text(encoding="utf-8")
            self.assertRegex(
                html,
                r'<link rel="canonical" href="https://diff\.im/.+?"|<link rel="canonical" href="https://diff\.im/">',
                f"Canonical link is missing from {html_page.relative_to(self.output_dir)}",
            )

    def test_generated_internal_links_resolve_to_html_pages(self) -> None:
        failures: list[str] = []
        html_pages = sorted(self.output_dir.rglob("*.html"))

        for html_page in html_pages:
            relative_page = html_page.relative_to(self.output_dir)
            if relative_page.parts and relative_page.parts[0] == "posts":
                continue

            parser = AnchorParser()
            parser.feed(html_page.read_text(encoding="utf-8"))
            for anchor in parser.anchors:
                href = anchor["href"]
                target = self.internal_html_target_for_href(html_page, href)
                if target and not target.exists():
                    failures.append(
                        f"{relative_page}: {href} -> {target.relative_to(self.output_dir)}"
                    )

        self.assertFalse(
            failures,
            "Rendered generated pages contain internal links that do not resolve:\n"
            + "\n".join(failures[:30]),
        )

    @unminified_output_only
    def test_post_pages_include_description_and_social_metadata(self) -> None:
        post_pages = sorted(self.output_dir.glob("blog/*/*/*/index.html"))
        self.assertTrue(post_pages, "Rendered site should include at least one post page.")

        html = post_pages[0].read_text(encoding="utf-8")
        self.assertIn('<meta name="description" content="', html)
        self.assertIn('<meta property="og:type" content="article">', html)
        self.assertIn('<meta name="twitter:card" content="summary">', html)
        self.assertIn('"@type":"BlogPosting"', html)
        self.assertNotIn("0001-01-01T00:00:00Z", html)

    @unminified_output_only
    def test_multilingual_pages_include_x_default_and_author_schema(self) -> None:
        html = (self.output_dir / "en" / "blog" / "2026" / "05" / "choose-money-or-passion" / "index.html").read_text(
            encoding="utf-8"
        )

        self.assertIn('hreflang="zh-CN"', html)
        self.assertIn('hreflang="en"', html)
        self.assertIn('hreflang="x-default"', html)
        self.assertIn('"@id":"https://diff.im/en/about/#person"', html)
        self.assertIn('"url":"https://diff.im/en/about/"', html)

    @unminified_output_only
    def test_language_auto_redirect_uses_translated_permalink(self) -> None:
        zh_html = (
            self.output_dir
            / "blog"
            / "2026"
            / "04"
            / "北美买房经验分享"
            / "index.html"
        ).read_text(encoding="utf-8")

        self.assertIn('var enTarget = "/en/blog/2026/04/homebuying-tips-from-four-houses/";', zh_html)
        self.assertNotIn("'/en' +", zh_html)
        self.assertIn("gtag('event', 'language_auto_redirect'", zh_html)
        self.assertIn("redirect_to: enTarget", zh_html)
        self.assertIn("redirect_has_translation: 'true'", zh_html)
        self.assertIn("language_auto_redirect_skipped", zh_html)
        self.assertIn("redirect_reason: 'missing_en_translation'", zh_html)

    @unminified_output_only
    def test_taxonomy_pages_are_noindex_and_excluded_from_sitemaps(self) -> None:
        zh_tag_html = (self.output_dir / "tags" / "life" / "index.html").read_text(encoding="utf-8")
        en_tag_html = (self.output_dir / "en" / "tags" / "life" / "index.html").read_text(encoding="utf-8")
        zh_sitemap = (self.output_dir / "zh-cn" / "sitemap.xml").read_text(encoding="utf-8")
        en_sitemap = (self.output_dir / "en" / "sitemap.xml").read_text(encoding="utf-8")

        self.assertIn('<meta name="robots" content="noindex,follow">', zh_tag_html)
        self.assertIn('<meta name="robots" content="noindex,follow">', en_tag_html)
        self.assertNotIn("/tags/", zh_sitemap)
        self.assertNotIn("/tags/", en_sitemap)
        self.assertNotIn("/categories/", zh_sitemap)
        self.assertNotIn("/categories/", en_sitemap)
        self.assertIn('hreflang="x-default"', zh_sitemap)
        self.assertIn('hreflang="x-default"', en_sitemap)

    @unminified_output_only
    def test_seo_title_override_keeps_article_heading(self) -> None:
        html = (
            self.output_dir
            / "en"
            / "blog"
            / "2026"
            / "05"
            / "one-person-company-non-developer-week-6"
            / "index.html"
        ).read_text(encoding="utf-8")

        self.assertIn("<title>One-Person Company, Week 6</title>", html)
        self.assertIn("<h1>One-Person Company Practice &amp; The Indie Developer Who Can&#39;t Code - Week 6</h1>", html)

    @unminified_output_only
    def test_blog_archive_embeds_legacy_wordpress_query_redirect_map(self) -> None:
        archive_html = self.rendered_page_for_href("/blog/").read_text(encoding="utf-8")
        self.assertIn("window.location.pathname !== '/blog/'", archive_html)
        self.assertIn('legacyPostId = params.get("p")', archive_html)
        self.assertIn('legacyPageId = params.get("page_id")', archive_html)
        self.assertIn('legacyAttachmentId = params.get("attachment_id")', archive_html)
        self.assertIn(f'"{KNOWN_WORDPRESS_ID}":"{KNOWN_WORDPRESS_REDIRECT}"', archive_html)
        self.assertIn(f'"{KNOWN_WORDPRESS_PAGE_ID}":"{KNOWN_WORDPRESS_PAGE_REDIRECT}"', archive_html)
        self.assertIn(f'"{KNOWN_WORDPRESS_ATTACHMENT_ID}":"{KNOWN_WORDPRESS_ATTACHMENT_REDIRECT}"', archive_html)

    def test_wordpress_query_redirect_targets_resolve(self) -> None:
        map_files = [
            ROOT / "data" / "wordpress_id_map.json",
            ROOT / "data" / "wordpress_page_id_map.json",
            ROOT / "data" / "wordpress_attachment_id_map.json",
        ]

        failures: list[str] = []
        for map_file in map_files:
            redirects = json.loads(map_file.read_text(encoding="utf-8"))
            self.assertIsInstance(redirects, dict)
            for legacy_id, target_path in redirects.items():
                target = self.rendered_page_for_href(str(target_path))
                if not target.exists():
                    failures.append(f"{map_file.name}:{legacy_id} -> {target_path}")

        self.assertFalse(
            failures,
            "WordPress query redirect maps point at missing pages:\n" + "\n".join(failures[:40]),
        )

    def test_wordpress_post_csv_and_json_redirect_maps_match(self) -> None:
        with (ROOT / "data" / "wordpress-url-map.csv").open("r", encoding="utf-8", newline="") as handle:
            csv_map = {
                row["wordpress_id"]: row["new_url"]
                for row in csv.DictReader(handle)
                if row.get("wordpress_id") and row.get("new_url")
            }

        json_map = json.loads((ROOT / "data" / "wordpress_id_map.json").read_text(encoding="utf-8"))

        self.assertEqual(csv_map, json_map)

    def test_rss_feeds_only_expose_language_specific_blog_posts(self) -> None:
        zh_home_links = self.rss_item_links("index.xml")
        zh_blog_links = self.rss_item_links("blog/index.xml")
        en_home_links = self.rss_item_links("en/index.xml")
        en_blog_links = self.rss_item_links("en/blog/index.xml")

        self.assertGreater(len(zh_home_links), 0)
        self.assertGreater(len(en_home_links), 0)
        self.assertEqual(zh_home_links, zh_blog_links)
        self.assertEqual(en_home_links, en_blog_links)
        self.assertTrue(all(link.startswith("https://diff.im/blog/") for link in zh_home_links))
        self.assertTrue(all(link.startswith("https://diff.im/en/blog/") for link in en_home_links))

        all_feed_links = zh_home_links + zh_blog_links + en_home_links + en_blog_links
        for page_path in TOP_LEVEL_PAGE_PATHS:
            self.assertNotIn(f"https://diff.im{page_path}", all_feed_links)
            self.assertNotIn(f"https://diff.im/en{page_path}", all_feed_links)

    @unminified_output_only
    def test_pages_advertise_language_specific_blog_rss(self) -> None:
        zh_home = (self.output_dir / "index.html").read_text(encoding="utf-8")
        en_home = (self.output_dir / "en" / "index.html").read_text(encoding="utf-8")

        self.assertIn('href="https://diff.im/blog/index.xml"', zh_home)
        self.assertIn('title="Diff客旅日志 Blog RSS"', zh_home)
        self.assertNotIn('href="https://diff.im/index.xml"', zh_home)

        self.assertIn('href="https://diff.im/en/blog/index.xml"', en_home)
        self.assertIn("Diff&#39;s Pilgrimage Notes Blog RSS", en_home)
        self.assertNotIn('href="https://diff.im/en/index.xml"', en_home)

    def test_robots_txt_mentions_sitemap(self) -> None:
        robots_txt = (self.output_dir / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("User-agent: *", robots_txt)
        self.assertIn("Sitemap: https://diff.im/sitemap.xml", robots_txt)

    # ---- Multilingual checks on the real content with the committed hugo.yaml ----

    def published_languages(self) -> list[str]:
        return [lang for lang in SITE_LANGUAGES if lang not in COMMITTED_DISABLED_LANGUAGES]

    def test_committed_config_matches_rollout_stage(self) -> None:
        self.assertEqual(tuple(committed_disabled_languages()), COMMITTED_DISABLED_LANGUAGES)
        self.assertLessEqual(set(COMMITTED_DISABLED_LANGUAGES), set(NEW_LANGUAGES))

    def test_published_language_homes_render_and_disabled_languages_do_not(self) -> None:
        for lang, (html_lang, prefix) in SITE_LANGUAGES.items():
            if lang in COMMITTED_DISABLED_LANGUAGES:
                self.assertFalse((self.output_dir / lang).exists(), f"disabled language {lang} must not be published")
                continue
            links = language_links(self.page_for(prefix))
            self.assertEqual(links.html_lang, html_lang, f"<html lang> of {prefix}")
            self.assertEqual(links.canonical, f"{SITE_URL}{prefix}")

    def test_disabled_languages_are_not_advertised(self) -> None:
        disabled_codes = {SITE_LANGUAGES[lang][0] for lang in COMMITTED_DISABLED_LANGUAGES}
        disabled_prefixes = tuple(SITE_LANGUAGES[lang][1] for lang in COMMITTED_DISABLED_LANGUAGES)
        failures: list[str] = []
        for page in self.html_pages():
            links = language_links(page)
            for code, href in links.alternates + links.switcher:
                if code in disabled_codes or (disabled_prefixes and url_path(href).startswith(disabled_prefixes)):
                    failures.append(f"{page.relative_to(self.output_dir)}: {code} -> {href}")
        self.assertFalse(failures, "Disabled languages are linked:\n" + "\n".join(failures[:30]))

    @unminified_output_only
    def test_zh_and_en_list_titles_are_unchanged(self) -> None:
        expected = {
            "/blog/": ("Posts", "Posts | Diff客旅日志"),
            "/tags/": ("Tags", "Tags | Diff客旅日志"),
            "/en/blog/": ("Posts", "Posts | Diff&#39;s Pilgrimage Notes"),
            "/en/tags/": ("Tags", "Tags | Diff&#39;s Pilgrimage Notes"),
        }
        for path, (heading, title) in expected.items():
            html = self.page_for(path).read_text(encoding="utf-8")
            self.assertRegex(html, rf"<h1 class=\"h1\"[^>]*>{re.escape(heading)}</h1>", path)
            self.assertIn(f"<title>{title}</title>", html, path)

    def test_404_only_carries_new_language_data_for_published_languages(self) -> None:
        html = (self.output_dir / "404.html").read_text(encoding="utf-8")
        # Minification renames local JS variables. Check the localized payload
        # and URL prefixes, which must survive in the actual deploy artifact.
        scripts = "\n".join(re.findall(r"<script\b[^>]*>(.*?)</script>", html, re.S))
        for lang in NEW_LANGUAGES:
            published = lang not in COMMITTED_DISABLED_LANGUAGES
            copy = I18N_FILES[lang].read_text(encoding="utf-8")
            title = re.search(r"(?m)^not_found_title:\s*(.+)$", copy)
            self.assertIsNotNone(title, lang)
            self.assertEqual(title.group(1).strip().strip('"') in scripts, published, lang)
            prefix = re.search(rf"[\"']/{lang}/[\"']", scripts) is not None
            self.assertEqual(prefix, published, lang)

    def test_zh_and_en_sample_urls_still_render(self) -> None:
        missing = [path for path in ZH_EN_SAMPLE_PATHS if not output_file_for_path(self.output_dir, path).exists()]
        self.assertFalse(missing, f"zh/en URLs disappeared: {missing}")

    def test_sitemap_index_and_robots_cover_every_published_language(self) -> None:
        index = ET.parse(self.output_dir / "sitemap.xml").getroot()
        namespace = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locations = [loc.text for loc in index.findall("./sm:sitemap/sm:loc", namespace)]
        self.assertEqual(locations, [f"{SITE_URL}/{lang}/sitemap.xml" for lang in self.published_languages()])
        for location in locations:
            sitemap = output_file_for_path(self.output_dir, url_path(location))
            self.assertTrue(sitemap.exists(), f"{location} is listed in the sitemap index but not rendered")
            ET.parse(sitemap)  # must be well-formed XML
        self.assertIn(f"Sitemap: {SITE_URL}/sitemap.xml", (self.output_dir / "robots.txt").read_text(encoding="utf-8"))

    def test_language_switcher_only_links_to_existing_translations(self) -> None:
        self.assert_switcher_matches_alternates()
        published_codes = [SITE_LANGUAGES[lang][0] for lang in self.published_languages()]
        switcher = [code for code, _ in language_links(self.output_dir / "index.html").switcher]
        self.assertEqual(switcher, published_codes)

    def test_hreflang_is_self_referencing_and_reciprocal(self) -> None:
        self.assert_hreflang_is_self_referencing_and_reciprocal()

    @unminified_output_only
    def test_new_language_pages_never_auto_redirect(self) -> None:
        self.assertIn("var enTarget", (self.output_dir / "index.html").read_text(encoding="utf-8"))
        for lang in NEW_LANGUAGES:
            for page in (self.output_dir / lang).rglob("*.html"):
                self.assertNotIn("var enTarget", page.read_text(encoding="utf-8"), str(page))

    def test_no_two_pages_share_a_permalink_except_known_collision(self) -> None:
        duplicates = duplicate_permalinks(published_permalinks())
        self.assertLessEqual(
            duplicates,
            KNOWN_SHARED_PERMALINKS,
            f"New permalink collisions: {sorted(duplicates - KNOWN_SHARED_PERMALINKS)}",
        )

    def test_i18n_copy_conventions(self) -> None:
        german = I18N_FILES["de"].read_text(encoding="utf-8")
        self.assertFalse(
            re.findall(r"\b(Sie|Ihr|Ihre|Ihren|Ihrem|Ihrer|Ihnen)\b", german),
            "German copy addresses readers with lowercase du (or neutrally), never Sie",
        )
        intros = {lang: re.search(r"^home_intro: (.*)$", I18N_FILES[lang].read_text(encoding="utf-8"), re.M).group(1)
                  for lang in NEW_LANGUAGES}
        self.assertIn("Je vis", intros["fr"])
        self.assertNotRegex(intros["fr"], r"\bVit\b")
        self.assertIn("lebe ich", intros["de"])
        self.assertNotRegex(intros["de"], r"\bLebt\b")

    def test_i18n_files_define_every_english_key(self) -> None:
        english = read_i18n_keys(I18N_FILES["en"])
        self.assertIn("date_format_long", english)
        for lang, path in I18N_FILES.items():
            self.assertTrue(path.exists(), f"Missing i18n file for {lang}: {path}")
            keys = read_i18n_keys(path)
            missing = sorted(set(english) - set(keys))
            self.assertFalse(missing, f"{path.name} is missing i18n keys: {missing}")
            for key, plural_forms in english.items():
                if plural_forms:
                    self.assertIn("other", keys[key], f"{path.name}:{key} needs an 'other' plural form")

    def test_every_html_file_is_one_complete_document(self) -> None:
        # Guards against two pages being written to one path (spliced or truncated HTML).
        problems = []
        for html_page in sorted(self.output_dir.rglob("*.html")):
            reason = incomplete_html_reason(html_page.read_text(encoding="utf-8", errors="replace"))
            if reason:
                problems.append(f"{html_page.relative_to(self.output_dir)}: {reason}")
        self.assertFalse(problems, problems[:20])

    def test_known_shared_zh_url_serves_one_fixed_post(self) -> None:
        # Known exception: both 简单 posts keep the old /blog/2011/10/简单/ route, but only the
        # 2011-10-24 post (the one production served before this change) is written there.
        for url in KNOWN_SHARED_PERMALINKS:
            html = output_file_for_path(self.output_dir, url_path(url)).read_text(encoding="utf-8")
            self.assertIsNone(incomplete_html_reason(html))
            self.assertIn("无论做人，还是心态，简单比复杂好吧。", html)
            self.assertNotIn("让事情变得简单，这就是价值。", html)

    def test_prebuilt_output_has_the_same_files_as_a_fresh_build(self) -> None:
        if not os.environ.get(PREBUILT_OUTPUT_ENV):
            self.skipTest("only meaningful when checking a prebuilt (deployed) directory")
        with tempfile.TemporaryDirectory() as fresh:
            subprocess.run(
                [hugo_binary(), "--quiet", "--destination", fresh],
                cwd=ROOT, check=True, capture_output=True, text=True,
            )
            fresh_files = sorted(path.relative_to(fresh).as_posix() for path in Path(fresh).rglob("*") if path.is_file())
        deployed_files = sorted(
            path.relative_to(self.output_dir).as_posix() for path in self.output_dir.rglob("*") if path.is_file()
        )
        self.assertEqual(deployed_files, fresh_files)


class RealContentAllLanguagesTests(LanguageLinkAssertions, unittest.TestCase):
    """The real content built with every language enabled (the stage-3 state).

    Whatever ko/de/fr translations have been synced into content/ are rendered
    here, so problems surface before the languages are activated.
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls._tempdir = tempfile.TemporaryDirectory()
        cls.output_dir = Path(cls._tempdir.name)
        cls.build_log = build_site(cls.output_dir, all_languages=True)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tempdir.cleanup()

    def test_every_language_home_renders_with_html_lang(self) -> None:
        for lang, (html_lang, prefix) in SITE_LANGUAGES.items():
            links = language_links(self.page_for(prefix))
            self.assertEqual(links.html_lang, html_lang, f"<html lang> of {prefix}")
            self.assertEqual(links.canonical, f"{SITE_URL}{prefix}")
            self.assertEqual([code for code, _ in links.switcher], [code for code, _ in SITE_LANGUAGES.values()])

    def test_sitemap_index_lists_every_language(self) -> None:
        index = (self.output_dir / "sitemap.xml").read_text(encoding="utf-8")
        self.assertEqual(
            re.findall(r"<loc>([^<]+)</loc>", index), [f"{SITE_URL}/{lang}/sitemap.xml" for lang in SITE_LANGUAGES]
        )
        for lang in SITE_LANGUAGES:
            ET.parse(self.output_dir / lang / "sitemap.xml")

    def test_language_switcher_only_links_to_existing_translations(self) -> None:
        self.assert_switcher_matches_alternates()

    def test_hreflang_is_self_referencing_and_reciprocal(self) -> None:
        self.assert_hreflang_is_self_referencing_and_reciprocal()

    def test_internal_links_resolve(self) -> None:
        self.assert_internal_links_resolve()

    def test_no_two_pages_share_a_permalink_except_known_collision(self) -> None:
        duplicates = duplicate_permalinks(published_permalinks(all_languages=True))
        self.assertLessEqual(
            duplicates,
            KNOWN_SHARED_PERMALINKS,
            f"New permalink collisions: {sorted(duplicates - KNOWN_SHARED_PERMALINKS)}",
        )

    def test_rendered_pages_have_no_missing_translations(self) -> None:
        self.assertNotIn("MISSING_TRANSLATION", self.build_log)

    def test_list_titles_are_localized(self) -> None:
        # Taxonomy list pages exist in every enabled language even before any content is synced.
        expected = {"/tags/": "Tags", "/en/tags/": "Tags", "/ko/tags/": "태그", "/de/tags/": "Schlagwörter", "/fr/tags/": "Étiquettes"}
        for path, heading in expected.items():
            html = self.page_for(path).read_text(encoding="utf-8")
            self.assertRegex(html, rf"<h1 class=\"h1\"[^>]*>{re.escape(heading)}</h1>", path)
        localized_blog = {"ko": "전체 글", "de": "Beiträge", "fr": "Articles"}
        for lang, heading in localized_blog.items():
            blog = self.output_dir / lang / "blog" / "index.html"
            if blog.exists():
                self.assertIn(f">{heading}</h1>", blog.read_text(encoding="utf-8"), lang)

    def test_no_file_is_written_by_two_pages(self) -> None:
        self.assertEqual(re.findall(r"Duplicate target paths: (\S+)", self.build_log), [])


@unittest.skipUnless(COMMITTED_DISABLED_LANGUAGES, "only meaningful while some languages are disabled")
class DisabledLanguagesDoNotLeakTests(unittest.TestCase):
    """With the committed config, synced ko/de/fr files must not change the published site at all."""

    @classmethod
    def setUpClass(cls) -> None:
        cls._tempdir = tempfile.TemporaryDirectory()
        temp_root = Path(cls._tempdir.name)
        cls.without_translations = temp_root / "content-zh-en"
        shutil.copytree(FIXTURE_CONTENT_DIR, cls.without_translations)
        for lang in COMMITTED_DISABLED_LANGUAGES:
            for translation in cls.without_translations.rglob(f"*.{lang}.md"):
                translation.unlink()
        cls.with_output = temp_root / "with-translations"
        cls.without_output = temp_root / "without-translations"
        build_site(cls.with_output, FIXTURE_CONTENT_DIR)
        build_site(cls.without_output, cls.without_translations)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tempdir.cleanup()

    def test_fixture_really_contains_translations(self) -> None:
        for lang in COMMITTED_DISABLED_LANGUAGES:
            self.assertTrue(list(FIXTURE_CONTENT_DIR.rglob(f"*.{lang}.md")), lang)

    def test_rendered_output_is_byte_identical(self) -> None:
        with_files = tree_files(self.with_output)
        without_files = tree_files(self.without_output)
        self.assertEqual(sorted(with_files), sorted(without_files))
        # hugo.yaml writes only one of the two 简单 posts to the shared zh URL, so every
        # file (that one included) must be byte-identical between the two builds.
        changed = sorted(path for path in with_files if with_files[path] != without_files[path])
        self.assertFalse(changed, f"Disabled-language content changed published files: {changed[:20]}")

    def test_no_disabled_language_output_or_pages(self) -> None:
        for lang in COMMITTED_DISABLED_LANGUAGES:
            self.assertFalse((self.with_output / lang).exists(), lang)
        def signature(rows: list[dict[str, str]]) -> list[tuple[str, ...]]:
            return sorted((row["permalink"], row["title"], row["date"], row["kind"], row["section"]) for row in rows)

        published = published_content(FIXTURE_CONTENT_DIR)
        self.assertEqual(signature(published), signature(published_content(self.without_translations)))
        suffixes = tuple(f".{lang}.md" for lang in COMMITTED_DISABLED_LANGUAGES)
        self.assertFalse([row["path"] for row in published if row["path"].endswith(suffixes)])

class TranslatedFixtureSiteTests(LanguageLinkAssertions, unittest.TestCase):
    """Real layouts + tests/fixtures/l10n_content (zh/en plus ko/de/fr translations), every language enabled."""

    TRANSLATED_POST = {
        "zh-cn": "/blog/2020/05/翻译示例/",
        "en": "/en/blog/2020/05/translation-example/",
        "ko": "/ko/blog/2020/05/translation-example/",
        "de": "/de/blog/2020/05/translation-example/",
        "fr": "/fr/blog/2020/05/translation-example/",
    }
    LOCALIZED_DATES = {
        "zh-cn": "2020年5月28日",
        "en": "May 28, 2020",
        "ko": "2020년 5월 28일",
        "de": "28. Mai 2020",
        "fr": "28 mai 2020",
    }

    @classmethod
    def setUpClass(cls) -> None:
        cls._tempdir = tempfile.TemporaryDirectory()
        cls.output_dir = Path(cls._tempdir.name)
        cls.build_log = build_site(cls.output_dir, FIXTURE_CONTENT_DIR, all_languages=True)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tempdir.cleanup()

    def test_translated_post_has_reciprocal_hreflang_canonical_and_x_default(self) -> None:
        expected_alternates = {SITE_LANGUAGES[lang][0]: f"{SITE_URL}{path}" for lang, path in self.TRANSLATED_POST.items()}
        for lang, path in self.TRANSLATED_POST.items():
            links = language_links(self.page_for(path))
            self.assertEqual(links.html_lang, SITE_LANGUAGES[lang][0])
            self.assertEqual(url_path(links.canonical or ""), path, "canonical must be self-referencing")
            alternates = dict(links.alternates)
            self.assertEqual(
                {code: url_path(href) for code, href in alternates.items() if code != "x-default"},
                {code: url_path(href) for code, href in expected_alternates.items()},
            )
            self.assertEqual(url_path(alternates["x-default"]), self.TRANSLATED_POST["en"])

    def test_language_switcher_only_links_to_existing_translations(self) -> None:
        self.assert_switcher_matches_alternates()

        translated = dict(language_links(self.page_for(self.TRANSLATED_POST["ko"])).switcher)
        self.assertEqual(
            {code: url_path(href) for code, href in translated.items()},
            {SITE_LANGUAGES[lang][0]: path for lang, path in self.TRANSLATED_POST.items()},
        )
        untranslated = dict(language_links(self.page_for("/blog/2021/03/仅中英文/")).switcher)
        self.assertEqual(url_path(untranslated["en"]), "/en/blog/2021/03/chinese-and-english-only/")
        for lang in NEW_LANGUAGES:
            self.assertEqual(untranslated[lang], f"/{lang}/", "missing translation must fall back to that language's home")

    def test_hreflang_is_self_referencing_and_reciprocal(self) -> None:
        self.assert_hreflang_is_self_referencing_and_reciprocal()

    def test_post_dates_are_localized(self) -> None:
        for lang, path in self.TRANSLATED_POST.items():
            html = self.page_for(path).read_text(encoding="utf-8")
            self.assertIn(f"<span>{self.LOCALIZED_DATES[lang]}</span>", html, lang)

    def test_rendered_pages_have_no_missing_translations(self) -> None:
        self.assertNotIn("MISSING_TRANSLATION", self.build_log)

    def test_new_language_pages_use_localized_metadata(self) -> None:
        html = self.page_for(self.TRANSLATED_POST["de"]).read_text(encoding="utf-8")
        self.assertIn('<meta property="og:locale" content="de_DE">', html)
        self.assertIn('"inLanguage":"de"', html)
        self.assertIn("Diffs Pilgertagebuch", html)
        self.assertNotIn("var enTarget", html)

    def test_navigation_only_lists_pages_that_exist_in_the_language(self) -> None:
        def nav_hrefs(path: str) -> list[str]:
            html = self.page_for(path).read_text(encoding="utf-8")
            nav = re.search(r'<nav class="side-nav">(.*?)</nav>', html, re.S)
            self.assertIsNotNone(nav)
            return re.findall(r'href="([^"]+)"', nav.group(1))

        self.assertEqual(nav_hrefs("/ko/"), ["/ko/", "/ko/blog/", "/ko/about/"])
        self.assertEqual(nav_hrefs("/de/"), ["/de/", "/de/blog/"])
        self.assertEqual(
            nav_hrefs("/en/"), ["/en/", "/en/blog/", "/en/projects/", "/en/now/", "/en/about/", "/en/links/"]
        )
        self.assert_internal_links_resolve()

    def test_list_and_taxonomy_titles_are_localized(self) -> None:
        expected = {
            "/blog/": "Posts",
            "/tags/": "Tags",
            "/categories/": "Categories",
            "/en/blog/": "Posts",
            "/en/tags/": "Tags",
            "/ko/blog/": "전체 글",
            "/ko/tags/": "태그",
            "/ko/categories/": "카테고리",
            "/de/blog/": "Beiträge",
            "/de/tags/": "Schlagwörter",
            "/de/categories/": "Kategorien",
            "/fr/blog/": "Articles",
            "/fr/tags/": "Étiquettes",
            "/fr/categories/": "Catégories",
            # Term titles keep the spelling from front matter (no English Title Case).
            "/fr/tags/foi-chrétienne/": "Foi chrétienne",
            "/de/tags/christlicher-glaube/": "Christlicher Glaube",
            "/ko/tags/기독교-신앙/": "기독교 신앙",
        }
        for path, heading in expected.items():
            html = self.page_for(path).read_text(encoding="utf-8")
            self.assertRegex(html, rf"<h1 class=\"h1\"[^>]*>{re.escape(heading)}</h1>", path)
            self.assertIn(f"<title>{html_escape(heading)} | ", html, path)

    def test_root_404_localizes_new_language_paths(self) -> None:
        html = (self.output_dir / "404.html").read_text(encoding="utf-8")
        self.assertIn("['/blog/', '/en/blog/', 'Blog']", html, "the zh/en 404 script must stay as it was")
        match = re.search(r"var notFoundLangs = (\{.*?\});\n", html)
        self.assertIsNotNone(match)
        data = json.loads(match.group(1))
        self.assertEqual(sorted(data), sorted(NEW_LANGUAGES))
        self.assertEqual(data["ko"]["home"], "/ko/")
        self.assertEqual(data["ko"]["blog"], "/ko/blog/")
        self.assertEqual(data["ko"]["htmlLang"], "ko")
        self.assertEqual(data["ko"]["title"], "페이지를 찾을 수 없습니다")
        self.assertEqual(data["de"]["title"], "Seite nicht gefunden")
        self.assertEqual(data["fr"]["title"], "Page introuvable")
        self.assertEqual(data["de"]["docTitle"], "Seite nicht gefunden | Diffs Pilgertagebuch")
        self.assertIn("Du kannst", data["de"]["body"])
        # The zh -> en auto-redirect on the root 404 must skip missing ko/de/fr URLs.
        redirect_guard = re.search(r"var otherLangHomes = (\[.*?\]);", html)
        self.assertIsNotNone(redirect_guard)
        self.assertEqual(json.loads(redirect_guard.group(1)), [f"/{lang}/" for lang in NEW_LANGUAGES])
        self.assertLess(html.index("var otherLangHomes"), html.index("var enTarget"))
        self.assertNotIn("var otherLangHomes", (self.output_dir / "index.html").read_text(encoding="utf-8"))
        ko_nav = {item["from"]: item["to"] for item in data["ko"]["nav"]}
        self.assertEqual(ko_nav["/about/"], "/ko/about/")
        self.assertEqual(ko_nav["/projects/"], "", "pages missing in ko must not be linked")

    def test_per_language_rss_and_sitemaps(self) -> None:
        for lang in NEW_LANGUAGES:
            channel = ET.parse(self.output_dir / lang / "blog" / "index.xml").getroot().find("channel")
            self.assertEqual(channel.findtext("language"), lang)
            links = [item.findtext("link") for item in channel.findall("item")]
            self.assertIn(f"{SITE_URL}{self.TRANSLATED_POST[lang]}", links)
            self.assertTrue(all(link.startswith(f"{SITE_URL}/{lang}/blog/") for link in links), links)
            home_links = [item.findtext("link") for item in ET.parse(self.output_dir / lang / "index.xml").getroot().iter("item")]
            self.assertEqual(home_links, links)

            sitemap = (self.output_dir / lang / "sitemap.xml").read_text(encoding="utf-8")
            ET.fromstring(sitemap)
            self.assertIn(f"<loc>{SITE_URL}{self.TRANSLATED_POST[lang]}</loc>", sitemap)
            self.assertIn('hreflang="x-default"', sitemap)
            self.assertNotIn("/tags/", sitemap)

    def test_known_shared_zh_permalink_is_not_advertised_by_translations(self) -> None:
        """Known exception: both 简单 posts render to /blog/2011/10/简单/ in zh."""
        shared_zh_path = "/blog/2011/10/简单/"
        own_en = {"simple": "/en/blog/2011/10/simple/", "simplicity": "/en/blog/2011/10/simplicity/"}
        for slug, en_path in own_en.items():
            for lang in NEW_LANGUAGES:
                path = f"/{lang}/blog/2011/10/{slug}/"
                links = language_links(self.page_for(path))
                alternates = {code: url_path(href) for code, href in links.alternates}
                switcher = {code: url_path(href) for code, href in links.switcher}
                self.assertEqual(url_path(links.canonical or ""), path)
                self.assertNotIn("zh-CN", alternates, path)
                self.assertNotIn(shared_zh_path, alternates.values(), path)
                self.assertNotIn(shared_zh_path, switcher.values(), path)
                self.assertEqual(switcher["zh-CN"], "/", path)
                self.assertEqual(alternates["en"], en_path, path)
                self.assertEqual(alternates["x-default"], en_path, path)
                for other in NEW_LANGUAGES:
                    self.assertEqual(alternates[other], f"/{other}/blog/2011/10/{slug}/", path)

            sitemap = (self.output_dir / "ko" / "sitemap.xml").read_text(encoding="utf-8")
            entry = re.search(rf"<loc>{re.escape(SITE_URL)}/ko/blog/2011/10/{slug}/</loc>(.*?)</url>", sitemap, re.S)
            self.assertIsNotNone(entry)
            self.assertNotIn('hreflang="zh-CN"', entry.group(1))

        zh_links = language_links(self.page_for(shared_zh_path))
        self.assertEqual({code for code, _ in zh_links.alternates}, {"zh-CN", "en", "x-default"})
        self.assertEqual([code for code, _ in zh_links.switcher], ["zh-CN", "en"])

    def test_no_new_permalink_collisions(self) -> None:
        self.assertEqual(
            duplicate_permalinks(published_permalinks(FIXTURE_CONTENT_DIR, all_languages=True)), KNOWN_SHARED_PERMALINKS
        )
        # Both 简单 posts keep the shared permalink, but hugo.yaml writes only one of them,
        # so Hugo must not report any file that two pages write to.
        duplicate_paths = re.findall(r"Duplicate target paths: (\S+)", self.build_log)
        self.assertEqual(duplicate_paths, [])


class EmptyNewLanguagesSiteTests(LanguageLinkAssertions, unittest.TestCase):
    """Every language enabled but no ko/de/fr content synced (e.g. a translation sync that lags behind)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls._tempdir = tempfile.TemporaryDirectory()
        temp_root = Path(cls._tempdir.name)
        content_dir = temp_root / "content"
        shutil.copytree(FIXTURE_CONTENT_DIR, content_dir)
        for lang in NEW_LANGUAGES:
            for translation in content_dir.rglob(f"*.{lang}.md"):
                translation.unlink()
        cls.output_dir = temp_root / "public"
        cls.build_log = build_site(cls.output_dir, content_dir, all_languages=True)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tempdir.cleanup()

    def test_empty_language_homes_render_without_dead_links(self) -> None:
        for lang in NEW_LANGUAGES:
            html_lang, prefix = SITE_LANGUAGES[lang]
            html = self.page_for(prefix).read_text(encoding="utf-8")
            self.assertIn(f'<html lang="{html_lang}">', html)
            nav = re.search(r'<nav class="side-nav">(.*?)</nav>', html, re.S)
            self.assertEqual(re.findall(r'href="([^"]+)"', nav.group(1)), [prefix])
            self.assertFalse((self.output_dir / lang / "blog").exists())
            self.assertNotIn("var enTarget", html)
            self.assertEqual(ET.parse(self.output_dir / lang / "index.xml").getroot().findall("./channel/item"), [])
            sitemap = (self.output_dir / lang / "sitemap.xml").read_text(encoding="utf-8")
            self.assertEqual(re.findall(r"<loc>([^<]+)</loc>", sitemap), [f"{SITE_URL}{prefix}"])
        self.assert_internal_links_resolve()
        self.assertNotIn("MISSING_TRANSLATION", self.build_log)

    def test_switcher_falls_back_to_language_homes(self) -> None:
        self.assert_switcher_matches_alternates()
        switcher = dict(language_links(self.page_for("/blog/2020/05/翻译示例/")).switcher)
        for lang in NEW_LANGUAGES:
            self.assertEqual(switcher[lang], f"/{lang}/")

    def test_zh_and_en_pages_only_gain_alternates_for_existing_pages(self) -> None:
        links = language_links(self.page_for("/blog/2020/05/翻译示例/"))
        self.assertEqual([code for code, _ in links.alternates], ["zh-CN", "en", "x-default"])
        home = language_links(self.page_for("/"))
        self.assertEqual([code for code, _ in home.alternates], ["zh-CN", "en", "ko", "de", "fr", "x-default"])
        self.assert_hreflang_is_self_referencing_and_reciprocal()


if __name__ == "__main__":
    unittest.main()
