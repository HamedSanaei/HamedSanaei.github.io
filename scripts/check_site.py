"""Check generated language pages, SEO metadata and local links."""

import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET
from md_reader_pages import MARKETPLACE, REPOSITORY, STABLE_VSIX, WINDOWS_INSTALLER, project_path, render_project_pages

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("fa", "en", "de")
PROFESSIONAL_PROFILES = {
    "https://github.com/HamedSanaei",
    "https://www.linkedin.com/in/hamedsanaei/",
    "https://stackoverflow.com/users/10190605/hamed-sanaei",
}


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.projects = []
        self.current_project = None
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag == "article" and attrs.get("class") == "project":
            self.current_project = []
            self.projects.append(self.current_project)
        if tag == "a" and self.current_project is not None:
            self.current_project.append(attrs["href"])

    def handle_endtag(self, tag):
        if tag == "article":
            self.current_project = None

    def find(self, tag, **attrs):
        return [a for t, a in self.tags if t == tag and all(a.get(k) == v for k, v in attrs.items())]


def check(root=ROOT):
    cname = root / "CNAME"
    host = cname.read_text(encoding="utf-8").strip() if cname.exists() else "hamedsanaei.github.io"
    base = f"https://{host}"
    expected = {lang: f"{base}/{lang}/" for lang in LANGUAGES}
    project_routes = {lang: project_path(lang) for lang in ("fa", "en")}
    project_urls = {lang: base + route for lang, route in project_routes.items()}
    for lang in LANGUAGES:
        text = (root / lang / "index.html").read_text(encoding="utf-8")
        page = Page(text)
        assert page.find("html", lang=lang, dir="rtl" if lang == "fa" else "ltr"), f"Incorrect lang/dir: {lang}"
        assert len(page.find("h1")) == 1, f"Expected one H1: {lang}"
        assert {tuple(links) for links in page.projects} == {
            (project_routes["fa" if lang == "fa" else "en"], REPOSITORY),
            ("https://github.com/HamedSanaei/Vendora", "https://vendorashop.ir/"),
            ("https://github.com/HamedSanaei/cloud", "https://parserver.ir/"),
            ("https://github.com/HamedSanaei/telegram-media-downloader-bot", "https://t.me/DownloadKadeBot"),
            ("https://pluspremium.ir/",),
        } and len(page.projects) == 5, f"Unexpected featured project links: {lang}"
        for profile in ("https://t.me/Hamed_Sanaei", "https://x.com/hamedsan"):
            assert page.find("a", href=profile), f"Missing social profile: {lang}: {profile}"
        assert page.find("link", rel="canonical") == [{"rel": "canonical", "href": expected[lang]}], f"Canonical: {lang}"
        alternates = {a["hreflang"]: a["href"] for a in page.find("link", rel="alternate")}
        assert alternates == {**expected, "x-default": expected["fa"]}, f"Hreflang: {lang}"
        assert page.find("meta", name="description")[0]["content"], f"Description: {lang}"
        assert page.find("meta", property="og:url")[0]["content"] == expected[lang]
        assert not page.find("meta", **{"http-equiv": "refresh"}), f"Language page redirects: {lang}"
        assert "noindex" not in text and "\ufffd" not in text, f"Indexing or encoding error: {lang}"
        assert len(page.find("a", **{"aria-current": "page", "href": f"/{lang}/"})) == 1
        for target in LANGUAGES:
            assert page.find("a", href=f"/{target}/", hreflang=target), f"Missing language link: {lang} -> {target}"
        for tag, attrs in page.tags:
            for name in ("href", "src"):
                value = attrs.get(name, "")
                if not value or urlsplit(value).scheme or value.startswith("#"):
                    continue
                path = root / unquote(urlsplit(value).path).lstrip("/")
                if path.is_dir():
                    path /= "index.html"
                assert path.is_file(), f"Broken local {name}: {lang}: {value}"
        start = text.index('<script type="application/ld+json">') + len('<script type="application/ld+json">')
        profile = json.loads(text[start:text.index("</script>", start)])
        assert profile["@type"] == "ProfilePage" and profile["url"] == expected[lang]
        person = profile["mainEntity"]
        assert person["@type"] == "Person" and person["url"] == expected[lang]
        assert PROFESSIONAL_PROFILES <= set(person["sameAs"]), f"Missing identity links in structured data: {lang}"
        assert all(page.find("a", href=url) for url in PROFESSIONAL_PROFILES), f"Missing visible profile links: {lang}"
        assert page.find("link", rel="icon", href="/favicon.png", sizes="96x96"), f"Missing favicon: {lang}"
        if lang == "fa":
            assert '"name": "حامد ثنائی"' in text
        print(f"PASS {lang}: language, links, canonical, hreflang, metadata, structured data")
    for route, generated in render_project_pages(base).items():
        text = (root / route.strip("/") / "index.html").read_text(encoding="utf-8")
        page = Page(text)
        lang = route.split("/")[1]
        assert text == generated, f"Rebuild the project page: {lang}"
        assert page.find("html", lang=lang, dir="rtl" if lang == "fa" else "ltr")
        assert len(page.find("h1")) == 1 and "noindex" not in text and "\ufffd" not in text
        assert page.find("link", rel="canonical")[0]["href"] == project_urls[lang]
        alternates = {a["hreflang"]: a["href"] for a in page.find("link", rel="alternate")}
        assert alternates == {**project_urls, "x-default": project_urls["fa"]}
        assert page.find("meta", property="og:url")[0]["content"] == project_urls[lang]
        assert page.find("a", href=project_routes["en" if lang == "fa" else "fa"])
        assert page.find("form", action=f"{REPOSITORY}/issues/new", method="get")
        assert page.find("input", name="title") and page.find("textarea", name="body")
        assert page.find("a", href=f"{REPOSITORY}/issues/new?template=feature_request.md")
        assert page.find("a", href=f"{REPOSITORY}/issues/new?template=bug_report.md")
        assert len(page.find("a", href=STABLE_VSIX)) == 2, f"Stable VSIX download buttons: {lang}"
        assert len(page.find("a", href=WINDOWS_INSTALLER)) == 2, f"Windows installer download buttons: {lang}"
        assert len(page.find("a", href=MARKETPLACE)) == 2, f"Marketplace install buttons: {lang}"
        assert page.find("a", href=f"{REPOSITORY}/releases")
        assert f"{REPOSITORY}/releases/download/v" not in text.replace(WINDOWS_INSTALLER, ""), f"Unexpected pinned download: {lang}"
        assert page.find("p", id="marketplace-updates") and page.find("p", id="vsix-updates")
        assert "code --install-extension md-reader-rtl-hs-latest.vsix" in text
        for _, attrs in page.tags:
            for name in ("href", "src"):
                value = attrs.get(name, "")
                if value.startswith("/"):
                    path = root / unquote(urlsplit(value).path).lstrip("/")
                    assert (path / "index.html" if path.is_dir() else path).is_file(), value
                if value.startswith("#"):
                    assert any(item.get("id") == value[1:] for _, item in page.tags), value
        social = urlsplit(page.find("meta", property="og:image")[0]["content"])
        assert social.netloc == host and (root / social.path.lstrip("/")).is_file()
        start = text.index('<script type="application/ld+json">') + len('<script type="application/ld+json">')
        structured = json.loads(text[start:text.index("</script>", start)])
        assert structured["url"] == project_urls[lang] and structured["inLanguage"] == lang
        assert structured["mainEntity"]["@type"] == "SoftwareApplication"
        assert structured["mainEntity"]["downloadUrl"] == STABLE_VSIX
        assert structured["mainEntity"]["installUrl"] == MARKETPLACE
        assert structured["breadcrumb"]["itemListElement"][-1]["item"] == project_urls[lang]
        print(f"PASS {route}: localized SEO, assets, download and GitHub feedback")
    redirect = Page((root / "index.html").read_text(encoding="utf-8"))
    assert redirect.find("meta", **{"http-equiv": "refresh", "content": "0; url=/fa/"})
    assert redirect.find("link", rel="canonical")[0]["href"] == expected["fa"]
    assert redirect.find("link", rel="icon", href="/favicon.png", sizes="96x96")
    sitemap = ET.parse(root / "sitemap.xml")
    urls = [e.text for e in sitemap.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
    expected_urls = set(expected.values()) | set(project_urls.values())
    assert len(urls) == len(expected_urls) and set(urls) == expected_urls
    robots = (root / "robots.txt").read_text(encoding="utf-8")
    assert "Allow: /" in robots and f"Sitemap: {base}/sitemap.xml" in robots
    print(f"PASS default redirect, sitemap and robots on {base}")


if __name__ == "__main__":
    check()
