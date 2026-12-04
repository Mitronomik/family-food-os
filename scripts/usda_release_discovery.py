"""Read the current USDA Foundation and SR Legacy CSV listings and archive bytes."""

import re
from dataclasses import dataclass
from datetime import date
from html.parser import HTMLParser
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import HTTPRedirectHandler, Request, build_opener

ORIGIN = "https://fdc.nal.usda.gov"
INDEX = ORIGIN + "/download-datasets/"
DATASETS = {"Foundation Foods": "foundation", "SR Legacy": "sr_legacy"}
FILES = {
    "foundation": "FoodData_Central_foundation_food_csv_",
    "sr_legacy": "FoodData_Central_sr_legacy_food_csv_",
}
MAX_ARCHIVE_BYTES = 64 * 1024 * 1024
MAX_INDEX_BYTES = 2 * 1024 * 1024


@dataclass(frozen=True)
class Release:
    kind: str
    edition: str
    url: str
    label: str
    correction: str | None


class ReleaseDiscoveryError(ValueError):
    """Missing or ambiguous source data; other unambiguous listings remain available."""

    def __init__(self, message, available):
        super().__init__(message)
        self.available = available


def _edition(url: str, kind: str) -> str:
    prefix = ORIGIN + "/fdc-datasets/" + FILES[kind]
    match = re.fullmatch(
        re.escape(prefix) + r"(\d{4}-\d{2}(?:-\d{2})?)\.zip", url, re.ASCII
    )
    if not match:
        raise ValueError(f"Недопустимая ссылка на архив USDA {kind}.")
    value = match[1]
    date.fromisoformat(value if len(value) == 10 else value + "-01")
    return value


def _clean(text):
    return " ".join(text.split())


class _Latest(HTMLParser):
    def __init__(self):
        super().__init__()
        self.heading = None
        self.latest = False
        self.table = False
        self.row = None
        self.cell = None
        self.anchor = None
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag in {"h1", "h2"}:
            if self.table:
                raise ReleaseDiscoveryError(
                    "Незакрытая таблица текущих выпусков USDA.", {}
                )
            self.heading = []
        elif tag == "table" and self.latest:
            self.table = True
        elif tag == "tr" and self.table:
            self.row = []
        elif tag == "td" and self.row is not None:
            self.cell = ([], [])
            self.row.append(self.cell)
        elif tag == "a" and self.cell is not None:
            self.anchor = (dict(attrs).get("href") or "", [])
            self.cell[1].append(self.anchor)
        elif tag == "br":
            self.handle_data(" ")

    def handle_endtag(self, tag):
        if tag in {"h1", "h2"} and self.heading is not None:
            self.latest = _clean("".join(self.heading)) == "Latest Downloads"
            self.heading = None
        elif tag == "a":
            self.anchor = None
        elif tag == "td":
            self.anchor = self.cell = None
        elif tag == "tr" and self.row is not None:
            if self.row:
                self.rows.append(self.row)
            self.anchor = self.cell = self.row = None
        elif tag == "table":
            self.table = False

    def handle_data(self, data):
        if self.heading is not None:
            self.heading.append(data)
        elif self.anchor is not None:
            self.anchor[1].append(data)
        elif self.cell is not None:
            self.cell[0].append(data)


def _parse(index: str) -> dict[str, Release]:
    parser = _Latest()
    parser.feed(index)
    parser.close()
    if parser.table or parser.row is not None:
        raise ReleaseDiscoveryError("Неполная таблица текущих выпусков USDA.", {})
    grouped = {kind: [] for kind in FILES}
    for row in parser.rows:
        kind = DATASETS.get(_clean("".join(row[0][0])))
        if kind is not None:
            grouped[kind].append(row)
    available = {}
    for kind, rows in grouped.items():
        if len(rows) != 1 or len(rows[0]) < 3:
            continue
        _, period, downloads = rows[0][:3]
        links = [(href, _clean("".join(text))) for href, text in downloads[1]]
        # An untrusted or duplicate CSV link in this row invalidates the dataset.
        csv = [
            (href, label)
            for href, label in links
            if re.search(r"\bCSV\b", label, re.IGNORECASE)
        ]
        if len(csv) != 1:
            continue
        href, label = csv[0]
        if not href.startswith(("/fdc-datasets/", ORIGIN + "/")):
            continue
        url = urljoin(INDEX, href)
        try:
            edition = _edition(url, kind)
        except ValueError:
            continue
        month = re.fullmatch(r"(\d{1,2})/(\d{4})", _clean("".join(period[0])), re.ASCII)
        if not month or edition[:7] != f"{month[2]}-{int(month[1]):02}":
            continue
        notice = _clean("".join(downloads[0])) or None
        available[kind] = Release(kind, edition, url, label, notice)
    missing = sorted(FILES.keys() - available.keys())
    if missing:
        raise ReleaseDiscoveryError(
            "Нет однозначной текущей ссылки USDA: " + ", ".join(missing), available
        )
    return available


class _USDAOnlyRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # A redirect to a different edition changes the identity of this request.
        allowed = {req.full_url}
        if req.full_url == INDEX:
            allowed.add(INDEX.rstrip("/"))
        if newurl not in allowed:
            fp.close()
            raise ValueError(
                "USDA перенаправляет запрос за пределы ожидаемого ресурса."
            )
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _strong_etag(value):
    if isinstance(value, str) and re.fullmatch(r'"[!#-~]{0,250}"', value):
        return value
    return None


def _get(url, limit, etags=(), *, known_size=None):
    headers = {"Accept-Encoding": "identity"}
    if etags:
        headers["If-None-Match"] = ", ".join(etags)
    opener = build_opener(_USDAOnlyRedirect())
    try:
        try:
            response = opener.open(Request(url, headers=headers), timeout=20)
        except HTTPError as exc:
            with exc:
                if exc.code != 304:
                    raise ValueError(f"USDA вернул HTTP {exc.code}.") from exc
                returned = exc.headers.get("ETag")
                if not etags or (returned is not None and returned not in etags):
                    raise ValueError(
                        "USDA не подтвердил ранее проверенный ETag."
                    ) from exc
                return None, returned or etags[0]
        with response:
            if response.status != 200:
                raise ValueError("Неполный ответ USDA.")
            size = response.headers.get("Content-Length")
            if size is not None and (
                not re.fullmatch(r"[0-9]{1,12}", size) or int(size) > limit
            ):
                raise ValueError("Недопустимый размер ответа USDA.")
            if (
                response.headers.get("Content-Encoding", "identity").lower()
                != "identity"
            ):
                raise ValueError("Неподдерживаемое кодирование ответа USDA.")
            returned = _strong_etag(response.headers.get("ETag"))
            if known_size is not None and returned in etags and size == str(known_size):
                return None, returned
            content = response.read(limit + 1)
            if (
                not content
                or len(content) > limit
                or (size is not None and len(content) != int(size))
            ):
                raise ValueError("Неверная длина ответа USDA.")
            return content, returned
    except (OSError, URLError, HTTPException) as exc:
        raise ValueError("Не удалось получить ответ USDA.") from exc


def latest_releases() -> dict[str, Release]:
    content, _ = _get(INDEX, MAX_INDEX_BYTES)
    return _parse(content.decode("utf-8-sig"))


def read_release(
    release: Release, *, etag: str | None = None
) -> tuple[bytes | None, str | None]:
    if (
        release.kind not in FILES
        or _edition(release.url, release.kind) != release.edition
    ):
        raise ValueError("Идентичность запрашиваемого выпуска USDA не совпала.")
    # Weak or malformed validators cannot authorize reuse of previously hashed bytes.
    validator = _strong_etag(etag)
    return _get(release.url, MAX_ARCHIVE_BYTES, (validator,) if validator else ())
