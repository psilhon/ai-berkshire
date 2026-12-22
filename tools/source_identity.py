"""核验工具共享的发布方标识。只能排除已知同源，转载关系仍需人工检查。"""
import unicodedata
from urllib.parse import urlsplit

_ALIASES = {
    "eastmoney.com": ("东方财富", "东方财富网", "eastmoney"),
    "cninfo.com.cn": ("巨潮资讯", "巨潮资讯网", "cninfo"),
    "aastocks.com": ("aastocks", "阿思达克"),
    "macrotrends.net": ("macrotrends",),
    "stockanalysis.com": ("stockanalysis",),
    "yahoo.com": ("yahoo", "yahoofinance", "雅虎财经"),
}
_EMPTY = {"", "-", "—", "?", "n/a", "na", "none", "null", "unknown",
          "未知", "无", "未提供", "待填", "待核验"}


def source_identity(value):
    if not isinstance(value, str):
        return None
    value = unicodedata.normalize("NFKC", value).casefold()
    name = "".join(c for c in value if not c.isspace() and unicodedata.category(c) != "Cf")
    if name in _EMPTY:
        return None
    if "://" in name or name.startswith("//") or "." in name.split("/")[0]:
        try:
            url = urlsplit(name if "://" in name or name.startswith("//") else "//" + name)
            if url.scheme not in ("", "http", "https") or not url.hostname:
                return None
            name = url.hostname.rstrip(".")
        except ValueError:
            return None
        if name.startswith("www."):
            name = name[4:]
    for domain, aliases in _ALIASES.items():
        if name in aliases or name.endswith("." + domain):
            return domain
    return name if name not in _EMPTY and any(c.isalnum() for c in name) else None


def publisher_identity(source: dict) -> str | None:
    publisher = source_identity(source.get("publisher"))
    url = source.get("url")
    if not publisher and isinstance(url, str) and url.strip().lower().startswith(("https://", "http://", "//")):
        return source_identity(url)
    return publisher
