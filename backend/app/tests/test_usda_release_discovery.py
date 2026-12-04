"""Small public-style HTML and transport fixtures for bounded USDA release discovery."""

import io
from dataclasses import replace
from email.message import Message
from urllib.error import HTTPError, URLError
from urllib.request import Request

import pytest

from scripts import usda_release_discovery as discovery

FOUNDATION = "/fdc-datasets/FoodData_Central_foundation_food_csv_2026-10-29.zip"
LEGACY = "/fdc-datasets/FoodData_Central_sr_legacy_food_csv_2018-04.zip"
NOTICE = "An issue with the CSV download was corrected on 11/19/2026"


def _row(name, period, url, label, note=""):
    return f"""<tr><td>{name}</td><td>{period}</td><td><a href="{url.replace("_csv_", "_json_")}">JSON</a>
        <a href="{url}">{label}</a><span>{note}</span></td><td>JSON<br>CSV</td></tr>"""


def _fd(*, url=FOUNDATION, label="October 2026 v2 (CSV)", note=NOTICE):
    return _row("Foundation Foods", "10/2026", url, label, note)


def _sr():
    return _row("SR Legacy", "04/2018", LEGACY, "April 2018 (CSV)")


def _index(*rows):
    return (
        "<h2>Latest Downloads</h2><h4>Releases</h4><table>"
        + "".join(rows)
        + "</table><h2>Historical Downloads</h2><table>"
        + _fd(label="October 2026 (CSV)", note="")
        + _sr()
        + "</table>"
    )


class Reply(io.BytesIO):
    status = 200

    def __init__(self, value, headers=None):
        super().__init__(value)
        self.headers = headers or {}


class Transport:
    def __init__(self, replies):
        self.replies = iter(replies)
        self.requests = []

    def open(self, request, timeout):
        self.requests.append(request)
        reply = next(self.replies)
        if isinstance(reply, Exception):
            raise reply
        return reply


def _wire(monkeypatch, *replies):
    fake = Transport(replies)
    monkeypatch.setattr(discovery, "build_opener", lambda handler: fake)
    return fake


def _error(code, etag=None):
    headers = Message()
    if etag is not None:
        headers["ETag"] = etag
    return HTTPError(discovery.ORIGIN + FOUNDATION, code, "test", headers, io.BytesIO())


def test_latest_discovery_distinguishes_correction_under_existing_url(monkeypatch):
    legacy = _sr()
    other = _row("Branded", "10/2026", FOUNDATION, "October (CSV)")
    previous = _index(legacy, _fd(label="October 2026 (CSV)", note=""))
    corrected = _index(other, _fd(note=NOTICE.replace(" ", "   ")), legacy)
    fake = _wire(monkeypatch, Reply(previous.encode()), Reply(corrected.encode()))
    old = discovery.latest_releases()
    current = discovery.latest_releases()
    assert set(current) == {"foundation", "sr_legacy"}
    assert current["foundation"] == discovery.Release(
        "foundation",
        "2026-10-29",
        discovery.ORIGIN + FOUNDATION,
        "October 2026 v2 (CSV)",
        NOTICE,
    )
    assert old["foundation"] == replace(
        current["foundation"], label="October 2026 (CSV)", correction=None
    )
    assert (
        old["sr_legacy"]
        == current["sr_legacy"]
        == discovery.Release(
            "sr_legacy", "2018-04", discovery.ORIGIN + LEGACY, "April 2018 (CSV)", None
        )
    )
    assert [r.full_url for r in fake.requests] == [discovery.INDEX] * 2


@pytest.mark.parametrize(
    "foundation",
    [
        "",
        _fd() + _fd(),
        _fd().replace(
            "</a><span>", f'</a><a href="{FOUNDATION}">Another (CSV)</a><span>'
        ),
        _fd(url="https://example.invalid" + FOUNDATION),
        _fd(url="//example.invalid" + FOUNDATION),
        _fd(url=LEGACY),
        _fd(url=FOUNDATION + "?token=test"),
        _fd(url=FOUNDATION.replace("10-29", "02-30")),
        _fd().replace("10/2026", "11/2026"),
    ],
)
def test_bad_row_never_falls_back_to_history_or_invalidates_other_dataset(
    monkeypatch, foundation
):
    _wire(monkeypatch, Reply(_index(foundation, _sr()).encode()))
    with pytest.raises(discovery.ReleaseDiscoveryError, match="foundation") as caught:
        discovery.latest_releases()
    assert set(caught.value.available) == {"sr_legacy"}


def test_conditional_retrieval_supports_real_304_and_new_bytes(monkeypatch):
    release = discovery._parse(_index(_fd(), _sr()))["foundation"]
    fake = _wire(
        monkeypatch,
        _error(304, '"old"'),
        Reply(b"new", {"ETag": '"new"', "Content-Length": "3"}),
    )
    assert discovery.read_release(release, etag='"old"') == (None, '"old"')
    assert discovery.read_release(release, etag='"old"') == (b"new", '"new"')
    assert [(r.full_url, r.get_header("If-none-match")) for r in fake.requests] == [
        (release.url, '"old"'),
        (release.url, '"old"'),
    ]


@pytest.mark.parametrize("invalid", ['W/"weak"', "unquoted", '"a"\r\nX-Test: z'])
def test_unusable_etag_cannot_suppress_fetch(monkeypatch, invalid):
    fake = _wire(monkeypatch, Reply(b"archive", {"ETag": invalid}))
    release = discovery._parse(_index(_fd(), _sr()))["foundation"]
    assert discovery.read_release(release, etag=invalid) == (b"archive", None)
    assert not fake.requests[0].has_header("If-none-match")


@pytest.mark.parametrize(
    "reply,etag",
    [
        (_error(304), None),
        (_error(304, '"changed"'), '"old"'),
        (_error(410), None),
        (URLError("test"), None),
        (Reply(b"x", {"Content-Length": "abc"}), None),
        (Reply(b"x", {"Content-Length": "2"}), None),
        (Reply(b"x", {"Content-Length": "67108865"}), None),
        (Reply(b"", {}), None),
        (Reply(b"x", {"Content-Encoding": "gzip"}), None),
    ],
)
def test_unusable_response_has_no_release_result(monkeypatch, reply, etag):
    _wire(monkeypatch, reply)
    release = discovery._parse(_index(_fd(), _sr()))["foundation"]
    with pytest.raises(ValueError):
        discovery.read_release(release, etag=etag)
    if isinstance(reply, Reply):
        assert reply.closed


def test_stream_bound_applies_even_without_reported_length(monkeypatch):
    monkeypatch.setattr(discovery, "MAX_ARCHIVE_BYTES", 3)
    _wire(monkeypatch, Reply(b"1234"))
    release = discovery._parse(_index(_fd(), _sr()))["foundation"]
    with pytest.raises(ValueError, match="длина"):
        discovery.read_release(release)


def test_manual_release_identity_cannot_select_another_resource(monkeypatch):
    fake = _wire(monkeypatch)
    release = discovery._parse(_index(_fd(), _sr()))["foundation"]
    for forged in (
        replace(release, url="https://example.invalid/" + FOUNDATION),
        replace(release, kind="sr_legacy"),
        replace(release, edition="2030-01"),
    ):
        with pytest.raises(ValueError):
            discovery.read_release(forged)
    assert not fake.requests


@pytest.mark.parametrize(
    "other",
    [
        "https://example.invalid/archive.zip",
        "http://fdc.nal.usda.gov" + FOUNDATION,
        discovery.ORIGIN + LEGACY,
        discovery.ORIGIN + FOUNDATION + "?download",
    ],
)
def test_urllib_redirect_validator_rejects_changed_resource_before_follow(other):
    body = io.BytesIO()
    original = Request(discovery.ORIGIN + FOUNDATION)
    with pytest.raises(ValueError):
        discovery._USDAOnlyRedirect().redirect_request(
            original, body, 302, "redirect", {}, other
        )
    assert body.closed


def test_truncated_latest_table_cannot_claim_historical_listing(monkeypatch):
    partial = "<h2>Latest Downloads</h2><table>" + _fd()
    for document in (
        partial + _sr(),
        partial + "<h2>Historical Downloads</h2><table>" + _sr() + "</table>",
    ):
        _wire(monkeypatch, Reply(document.encode()))
        with pytest.raises(discovery.ReleaseDiscoveryError) as caught:
            discovery.latest_releases()
        assert not caught.value.available
