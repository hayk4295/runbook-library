"""Validate and browse local troubleshooting runbooks without executing their steps."""
import argparse
import json
from pathlib import Path
import re
import sys

LIMIT = 256 * 1024
KEY = re.compile(r"[a-z][a-z0-9-]{0,63}")
EXPECTED = {"id", "title", "service", "tags", "symptoms", "prerequisites", "steps", "escalate_when"}


def string(value):
    return isinstance(value, str) and bool(value.strip())


def strings(value):
    return isinstance(value, list) and bool(value) and all(string(x) for x in value)


def read(path):
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError(f"{path.name}: exceeds 256 KiB")
    try:
        record = json.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"{path.name}: invalid JSON") from exc
    if not isinstance(record, dict) or set(record) != EXPECTED:
        raise ValueError(f"{path.name}: expected fields {', '.join(sorted(EXPECTED))}")
    if not string(record["id"]) or not KEY.fullmatch(record["id"]):
        raise ValueError(f"{path.name}: invalid runbook id")
    for name in ("title", "service", "escalate_when"):
        if not string(record[name]):
            raise ValueError(f"{path.name}: {name} must be text")
    for name in ("tags", "symptoms", "prerequisites"):
        if not strings(record[name]):
            raise ValueError(f"{path.name}: {name} must contain nonempty text items")
    if (not isinstance(record["steps"], list) or not record["steps"]
            or not all(isinstance(step, dict) and set(step) == {"action", "expect"}
                       and all(string(x) for x in step.values()) for step in record["steps"])):
        raise ValueError(f"{path.name}: each step must contain action and expect text")
    return record


def load(directory):
    if not directory.is_dir():
        raise ValueError("Runbook directory does not exist")
    paths = sorted(directory.glob("*.json"))
    if not 1 <= len(paths) <= 500:
        raise ValueError("Expected 1–500 runbook JSON files")
    books = {}
    for path in paths:
        record = read(path)
        if record["id"] in books:
            raise ValueError(f"{path.name}: duplicate runbook id {record['id']!r}")
        books[record["id"]] = record
    return books


def search(books, query, service):
    terms = re.findall(r"[\w-]+", query.casefold())
    output = []
    for item in books.values():
        if service and item["service"].casefold() != service.casefold():
            continue
        weights = [
            (4, item["id"] + " " + item["title"]),
            (3, item["service"] + " " + " ".join(item["tags"])),
            (1, " ".join(item["symptoms"] + [step["action"] for step in item["steps"]])),
        ]
        scores = [sum(weight for weight, field in weights if term in field.casefold()) for term in terms]
        if all(scores):
            output.append({key: item[key] for key in ("id", "title", "service")} | {"score": sum(scores)})
    return sorted(output, key=lambda row: (-row["score"], row["id"]))


def markdown(book):
    lines = [f"# {book['title']}", "", f"Service: {book['service']}", "", "## Symptoms"]
    lines += [f"- {item}" for item in book["symptoms"]]
    lines += ["", "## Prerequisites"] + [f"- {item}" for item in book["prerequisites"]]
    lines += ["", "## Steps"]
    for i, step in enumerate(book["steps"], 1):
        lines.extend((f"{i}. {step['action']}", f"   Expected: {step['expect']}"))
    lines += ["", "## Escalate when", book["escalate_when"]]
    return "\n".join(lines)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--library", type=Path, default=Path(__file__).resolve().parent)
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("validate")
    find = sub.add_parser("search")
    find.add_argument("query", nargs="?", default="")
    find.add_argument("--service")
    show = sub.add_parser("show")
    show.add_argument("id")
    args = cli.parse_args(argv)
    try:
        books = load(args.library)
        if args.command == "show":
            if args.id not in books:
                raise ValueError(f"Unknown runbook id: {args.id!r}")
            print(markdown(books[args.id]))
            return 0
        result = ({"valid": len(books), "ids": sorted(books)} if args.command == "validate"
                  else search(books, args.query, args.service))
    except (ValueError, OSError) as exc:
        print(f"runbooks: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
