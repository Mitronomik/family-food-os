"""Compare a private accepted receipt with a review-only proposal, offline."""

import argparse
import json
import os
import stat
from pathlib import Path

from scripts.recipe_diff import (
    DIFF_SCHEMA,
    MAX_INPUT_BYTES,
    PUBLICATION_GATE,
    REVIEW_DECISIONS,
    DiffBlocked,
    compare_candidate_a,
    digest_bytes,
    parse_json,
    require,
    validate_marker,
)

OUTPUT_MARKER_SCHEMA = "RECIPE_DIFF_ARTIFACTS_V1"


def _read_regular(path):
    # No symlink/special-file reads; cap memory independently of reported size.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        require(stat.S_ISREG(os.fstat(stream.fileno()).st_mode), "INVALID_INPUT_FILE")
        raw = stream.read(MAX_INPUT_BYTES + 1)
    require(len(raw) <= MAX_INPUT_BYTES, "INPUT_TOO_LARGE")
    return raw


def read_diff(receipt_dir, proposal_path):
    snapshot = _read_regular(receipt_dir / "snapshot.json")
    markdown = _read_regular(receipt_dir / "review.md")
    marker = _read_regular(receipt_dir / "complete.json")
    proposal = _read_regular(proposal_path)
    validate_marker(snapshot, markdown, parse_json(marker))
    result = compare_candidate_a(parse_json(snapshot), parse_json(proposal))
    return {
        **result,
        "input_file_sha256": {
            "snapshot.json": digest_bytes(snapshot),
            "review.md": digest_bytes(markdown),
            "complete.json": digest_bytes(marker),
            "proposal.json": digest_bytes(proposal),
        },
    }


def _json_text(report):
    return (
        json.dumps(
            report, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False
        )
        + "\n"
    )


def _markdown(report):
    lines = [
        "# Сравнение рецепта с проектом изменений",
        "",
        f"Статус: `{report['status']}`.",
        "",
    ]
    if report["status"] == "BLOCKED":
        lines.append(f"Причина: `{report['reason']}`.")
        lines.append("Контекст снимка: не подтверждён.")
    else:
        scope = report["receipt_scope"]
        scope_label = {
            "DISPOSABLE_TEST": "Синтетический тестовый снимок.",
            "OPERATOR_DECLARED_TARGET_SNAPSHOT": (
                "Целевой снимок по заявлению оператора; "
                "происхождение файла независимо не подтверждено."
            ),
        }[scope]
        lines.extend(
            [f"Контекст снимка: `{scope}`. {scope_label}", ""]
        )
        lines.extend(
            [
                f"Рецепт: `{report['recipe_code']}`.",
                f"SHA-256 сравнения: `{report['comparison_sha256']}`.",
                "",
                "Сравнивается сохранённый предшественник с проектом, не две опубликованные версии.",
                "",
            ]
        )
        for change in report["changes"]:
            lines.extend(
                [
                    f"## Шаг {change['position']}",
                    "",
                    f"- Было: {change['before']}",
                    f"- Предлагается: {change['after']}",
                    "",
                ]
            )
        lines.extend(
            [
                "Различие текста не доказывает различие технологии. Эквивалентность не оценивалась.",
                "Неизменённые группы относятся только к проекту изменений.",
                "Показатели пищевой ценности принадлежат предшественнику; применимость к преемнику не подтверждена.",
                "",
            ]
        )
    lines.extend(
        ["Публикация не разрешена. Предметные согласования не предоставлены.", ""]
    )
    return "\n".join(lines)


def _write_private(path, content):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())


def write_artifacts(output_dir, report):
    files = {
        "diff.json": _json_text(report).encode("utf-8"),
        "review.md": _markdown(report).encode("utf-8"),
    }
    marker = _json_text(
        {
            "schema": OUTPUT_MARKER_SCHEMA,
            "files": {name: digest_bytes(raw) for name, raw in files.items()},
        }
    ).encode("utf-8")
    output_dir.mkdir(mode=0o700)
    for name, raw in files.items():
        _write_private(output_dir / name, raw)
    _write_private(output_dir / "complete.json", marker)


def _validate_output(output, receipt_dir, proposal):
    destination = output.resolve()
    for path in (receipt_dir.resolve(), proposal.resolve()):
        require(
            not destination.is_relative_to(path)
            and not path.is_relative_to(destination),
            "OUTPUT_OVERLAP",
        )


def blocked(reason):
    return {
        "schema": DIFF_SCHEMA,
        "status": "BLOCKED",
        "mode": "BASE_TO_PROPOSAL",
        "reason": reason,
        "comparison_sha256": None,
        "review_decisions": dict(REVIEW_DECISIONS),
        "publication_gate": PUBLICATION_GATE,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt-dir", type=Path, required=True)
    parser.add_argument("--proposal", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        _validate_output(args.output_dir, args.receipt_dir, args.proposal)
    except (DiffBlocked, OSError, RuntimeError):
        print(_json_text(blocked("OUTPUT_UNAVAILABLE")), end="")
        raise SystemExit(2) from None
    try:
        report = read_diff(args.receipt_dir, args.proposal)
    except DiffBlocked as exc:
        report = blocked(str(exc))
    except (OSError, ValueError, TypeError, KeyError, UnicodeError, RecursionError):
        report = blocked("INPUT_INVALID_OR_UNAVAILABLE")
    try:
        write_artifacts(args.output_dir, report)
    except (OSError, RuntimeError):
        report = blocked("OUTPUT_UNAVAILABLE")
    print(_json_text(report), end="")
    if report["status"] == "BLOCKED":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
