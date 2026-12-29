"""Build the two static Md Reader RTL project pages."""

import html
import json
from hashlib import sha256
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/md-reader-rtl"
REPOSITORY = "https://github.com/HamedSanaei/md-reader-rtl"
VSIX_FILENAME = "md-reader-rtl-hs-latest.vsix"
STABLE_VSIX = f"{REPOSITORY}/releases/latest/download/{VSIX_FILENAME}"
WINDOWS_INSTALLER = f"{REPOSITORY}/releases/latest/download/MdReaderRTL-latest-win-x64-setup.exe"
MARKETPLACE = "https://marketplace.visualstudio.com/items?itemName=HamedSanaei.md-reader-rtl-hs"
LOCALES = {"fa": "fa_IR", "en": "en_US"}


def project_path(language):
    return f"/{language}/md-reader-rtl/"


def file_version(name):
    # Git may check out text assets with CRLF on Windows.
    text = (ASSETS / name).read_text(encoding="utf-8")
    return sha256(text.encode("utf-8")).hexdigest()[:12]


def render_project_pages(base):
    translations = json.loads((ROOT / "src/md_reader_translations.json").read_text(encoding="utf-8"))
    template = Template((ROOT / "src/md_reader.html").read_text(encoding="utf-8"))
    urls = {language: base + project_path(language) for language in LOCALES}
    alternate_links = {**urls, "x-default": urls["fa"]}
    alternates = "\n".join(
        f'  <link rel="alternate" hreflang="{language}" href="{url}">'
        for language, url in alternate_links.items()
    )
    image = f"{base}/assets/md-reader-rtl/social.png"
    sample = (ASSETS / "atlas-guide.md").read_text(encoding="utf-8").rstrip()
    pages = {}
    for lang, locale in LOCALES.items():
        copy = translations[lang]
        url = urls[lang]
        other = next(language for language in LOCALES if language != lang)
        software = {
            "@type": "SoftwareApplication",
            "name": "Md Reader RTL",
            "url": url,
            "inLanguage": lang,
            "description": copy["description"],
            "applicationCategory": "DeveloperApplication",
            "operatingSystem": "Windows, macOS, Linux",
            "softwareRequirements": "Visual Studio Code Desktop 1.90+",
            "downloadUrl": STABLE_VSIX,
            "installUrl": MARKETPLACE,
            "image": image,
            "license": f"{REPOSITORY}/blob/main/LICENSE",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            "author": {"@type": "Person", "@id": f"{base}/#person", "name": copy["portfolio"]},
        }
        data = {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": copy["title"],
            "url": url,
            "inLanguage": lang,
            "mainEntity": software,
            "breadcrumb": {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": copy["portfolio"], "item": f"{base}/{lang}/"},
                    {"@type": "ListItem", "position": 2, "name": "Md Reader RTL", "item": url},
                ],
            },
        }
        values = {name: html.escape(value) for name, value in copy.items()}
        pages[project_path(lang)] = template.substitute(
            values, lang=lang, direction="rtl" if lang == "fa" else "ltr",
            canonical=url, alternates=alternates, locale=locale, other_locale=LOCALES[other],
            social_image=image, style_version=file_version("project.css"), script_version=file_version("project.js"),
            en_current=' aria-current="page"' if lang == "en" else "",
            fa_current=' aria-current="page"' if lang == "fa" else "",
            structured_data=json.dumps(data, ensure_ascii=False, indent=2).replace("<", "\\u003c"),
            repository=REPOSITORY, vsix=STABLE_VSIX, vsix_filename=VSIX_FILENAME,
            marketplace=MARKETPLACE, windows_installer=WINDOWS_INSTALLER, sample_source=html.escape(sample),
        )
    return pages
