"""Check a local Markdown feature tracker without changing its files."""

import argparse
import re
from collections.abc import Iterator
from graphlib import TopologicalSorter
from pathlib import Path
from typing import TypedDict

_CRITERION = r"([A-Z]+[0-9]+)\. (\S.*)"
_SPEC_ITEM = re.compile(r"- " + _CRITERION)
# A typo in a list item must not silently remove work from the specification.
_SPEC_CANDIDATE = re.compile(
    r"\s*(?:(?:[-+*]|[0-9]+[.)])\s*(?:\[[^\]]*\](?!\()"
    r"|[a-zA-Z]+[0-9]+|(?:\*\*|__|\[|`)?[A-Z]+[ -]?[0-9]+[.:])"
    r"|\[[ xX]\]|[a-zA-Z]+[0-9]+[.:])"
)
# Requirements people write another way: as a heading, a table row, bold text or
# a numbered line. Skipping one makes unfinished work look finished.
_ID = r"(?:[A-Z]{1,6}[ -]?[0-9]+(?:\.[0-9]+)*|(?i:requirement|criterion) ?[0-9]+)"
_LABELED = re.compile(
    r"\s*(?:"
    rf"(?:[-+*]|[0-9]+[.)]|#{{1,6}})\s+(?:\*\*|__|`|\[)?({_ID})\b"
    rf"|\|\s*(?:\*\*|__|`|\[)?({_ID})(?:\*\*|__|`|\]\([^)]*\))?\s*\|"
    rf"|(?:\*\*|__)({_ID})\b"
    rf"|({_ID})(?:[.:)]| [-\u2013\u2014])\s"
    r")"
)
_REQUIREMENT_WORD = re.compile(r"\b(?:MUST|SHALL)\b")
_LISTED = re.compile(r"\s*(?:[-+*]|[0-9]+[.)])\s+\S|\s*\|(?!\s*:?-)")
_REQUIREMENT_TITLE = re.compile(r"\b(?:requirements?|criteria|criterion)\b", re.I)
_ITEM = re.compile(r"- \[([x ])\] " + _CRITERION)
_PROOF = re.compile(r"- ([A-Z]+[0-9]+) \| ([^|]+) \| ([^|]+)")
_LABELS = {
    "needs-triage",
    "needs-info",
    "ready-for-human",
    "ready-for-agent",
    "wontfix",
}
_READY = {"ready-for-human", "ready-for-agent"}
_ACTIVE = {"claimed", "verified"}
_STATES = {"open", "claimed", "blocked", "verified", "dropped"}
_STAGES = {"align", "trace", "evaluate", "improve", "review"}


class _Ticket(TypedDict):
    id: str
    title: str
    status: str
    state: str
    stage: str
    scope: str
    revision: str
    blockers: list[str]
    criteria: dict[str, str]
    proof: dict[str, str]


def _field(body: str, field: str, choices: set[str] | None = None) -> str:
    values = re.findall(rf"^{field}:([^\n]*)$", body, re.MULTILINE)
    if len(values) != 1 or not (value := values[0].strip()):
        raise ValueError(f"expected one nonempty {field} field")
    if choices and value not in choices:
        raise ValueError(f"invalid {field} {value!r}")
    return value


def _read(root: Path, path: Path) -> str:
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"{path} escapes project")
    return path.read_text(encoding="utf-8")


def _ticket(
    root: Path, path: Path, revision: str, scope: str, remaining: dict[str, str]
) -> _Ticket:
    sections = re.split(r"^## (.+)$", _read(root, path), flags=re.MULTILINE)
    if len(set(sections[1::2])) != len(sections[1::2]):
        raise ValueError("duplicate section")
    contents = dict(zip(sections[1::2], sections[2::2], strict=True))
    if not contents.get("Verification", "").strip():
        raise ValueError("missing verification procedure")
    if "Evidence" not in contents or "Acceptance criteria" not in contents:
        raise ValueError("missing required section")
    body = sections[0]
    header = body.partition("\n")[0]
    heading = re.fullmatch(r"# ([0-9]{2}) (\S.*)", header)
    if not heading or not re.fullmatch(heading[1] + r"-.+\.md", path.name):
        raise ValueError("ticket number and heading must match")
    state = _field(body, "State", _STATES)
    status = _field(body, "Status", _LABELS)
    if state in _ACTIVE and status not in _READY:
        raise ValueError("active or verified work requires a ready triage status")
    blockers = _field(body, "Blocked by")
    checked: set[str] = set()
    criteria: dict[str, str] = {}
    proof: dict[str, str] = {}
    for section, text in ({"Header": body} | contents).items():
        if section == "Comments":
            continue
        for line in text.splitlines():
            if not line.strip():
                continue
            if section == "Acceptance criteria":
                if not (match := _ITEM.fullmatch(line.rstrip())):
                    raise ValueError(f"malformed Acceptance criteria row {line!r}")
                flag, key, description = match.groups()
                if remaining.pop(key, None) != description:
                    raise ValueError(f"duplicate, unknown or changed criterion {key}")
                criteria[key] = description
                if flag == "x":
                    checked.add(key)
            elif section == "Evidence":
                if not (match := _PROOF.fullmatch(line)):
                    raise ValueError(f"malformed Evidence row {line!r}")
                key, filename, reason = (part.strip() for part in match.groups())
                if key in proof or not any(c.isalnum() for c in reason):
                    raise ValueError(f"duplicate or unexplained proof for {key}")
                relative = Path(filename)
                target = root / relative
                if (
                    relative.is_absolute()
                    or ".." in relative.parts
                    or not target.resolve().is_relative_to(root)
                    or not target.is_file()
                ):
                    raise ValueError(f"missing or unsafe proof for {key}: {filename}")
                proof[key] = relative.as_posix()
            elif _ITEM.fullmatch(line.rstrip()) or _PROOF.fullmatch(line):
                raise ValueError(f"criterion or proof in unexpected section {section}")
    if checked != proof.keys():
        raise ValueError(f"proof mismatch for {sorted(checked ^ proof.keys())}")
    if state == "verified" and checked != criteria.keys():
        raise ValueError("verified tickets require all criteria checked")
    comments = contents.get("Comments", "")
    try:
        if state == "verified":
            _field(comments, "Closure")
        elif state == "dropped":
            _field(comments, "Dropped by")
            _field(comments, "Reason")
    except ValueError as exc:
        raise ValueError(f"Comments: {exc}") from exc
    if not criteria:
        raise ValueError("no criteria")
    return {
        "id": heading[1],
        "title": heading[2],
        "state": state,
        "stage": _field(body, "Stage", _STAGES),
        "status": status,
        "scope": _field(body, "Scope", {scope}),
        "revision": _field(body, "Revision", {revision}),
        "blockers": [] if blockers == "none" else blockers.split(", "),
        "criteria": criteria,
        "proof": proof,
    }


def _active_lines(spec: str) -> Iterator[tuple[int, str]]:
    """Skip fenced examples and history, retaining source line numbers."""
    fence = ""
    history_depth = 0
    for number, line in enumerate(spec.splitlines(), 1):
        if fence:
            if re.fullmatch(re.escape(fence) + re.escape(fence[0]) + "*", line.strip()):
                fence = ""
            continue
        if marker := re.match(r"^ {0,3}(`{3,}|~{3,})", line):
            fence = marker[1]
            continue
        if heading := re.match(r"^ {0,3}(#{1,6})\s+(.+)", line):
            depth = len(heading[1])
            if history_depth and depth > history_depth:
                continue
            title = heading[2].strip(" #").casefold()
            history_depth = depth if title in {"history", "revision history"} else 0
        if not history_depth:
            yield number, line


def _criteria(spec: str) -> dict[str, str]:
    """Return the criteria by ID. Report anything that looks like one but isn't."""
    found: dict[str, str] = {}
    unread: list[tuple[int, str, str]] = []
    depth = 0  # of the heading that opened the requirements, or 0 outside them
    titles: list[tuple[int, int, str]] = []  # sentence-like headings still open
    lines = list(_active_lines(spec))
    for index, (number, line) in enumerate(lines):
        if match := _SPEC_ITEM.fullmatch(line.rstrip()):
            key, text = match.groups()
            if key in found:
                raise ValueError(f"spec.md:{number}: duplicate criterion {key}")
            found[key] = text
            titles.clear()
            continue
        labeled = _LABELED.match(line)
        label = next(filter(None, labeled.groups()), "") if labeled else ""
        heading = re.match(r" {0,3}(#{1,6})\s", line)
        if not label and heading:
            level = len(heading[1])
            # A sentence as a heading, with no criterion below it, may be one itself.
            while titles and titles[-1][0] >= level:
                unread.append((titles[-1][1], "", titles.pop()[2]))
            inside = depth and level > depth
            if inside and len(line.split()) > 4:
                titles.append((level, number, line))
            if not inside:
                depth = level if _REQUIREMENT_TITLE.search(line) else 0
            continue
        # The row above a table's dashes names its columns.
        names_columns = index + 1 < len(lines) and re.match(
            r"\s*\|\s*:?-", lines[index + 1][1]
        )
        if (
            _SPEC_CANDIDATE.match(line)
            or label
            or _REQUIREMENT_WORD.search(line)
            or (depth and _LISTED.match(line) and not names_columns)
        ):
            unread.append((number, label, line))
    unread += [(number, "", line) for _, number, line in titles]
    for number, label, line in sorted(unread):
        # A table or heading may refer to a criterion that's written out elsewhere.
        if label in found and not _SPEC_CANDIDATE.match(line):
            continue
        raise ValueError(
            f"spec.md:{number}: this looks like a criterion the checker can't read: "
            f'{line.strip()}. Write it as "- S1. What must hold". Move old ones '
            'under "## History".'
        )
    return found


def _load(root: Path, folder: Path) -> list[_Ticket]:
    spec = _read(root, folder / "spec.md")
    # Only the active header can authorize work. Ignore history and examples.
    header = re.split(r"^\s*(?:##+\s|```|~~~)", spec, maxsplit=1, flags=re.MULTILINE)[0]
    try:
        revision = _field(header, "Revision")
        scope = _field(header, "Scope")
        status = _field(header, "Status", _LABELS)
        alignment = _field(header, "Alignment", {"confirmed", "proposed"})
        _field(header, "Authority")
    except ValueError as exc:
        raise ValueError(f"spec.md: {exc}") from exc
    remaining = _criteria(spec)
    if not remaining:
        raise ValueError("spec lacks criteria")
    tickets: dict[str, _Ticket] = {}
    for path in sorted((folder / "issues").glob("*.md")):
        try:
            ticket = _ticket(root, path, revision, scope, remaining)
            if ticket["state"] in _ACTIVE and (
                status not in _READY or alignment != "confirmed"
            ):
                raise ValueError(
                    "claimed or verified work requires a ready parent spec "
                    "with Alignment: confirmed"
                )
        except ValueError as exc:
            raise ValueError(f"{path.name}: {exc}") from exc
        number = ticket["id"]
        if number in tickets:
            raise ValueError(f"duplicate ticket {number}")
        tickets[number] = ticket
    if remaining:
        raise ValueError(f"unassigned criteria {', '.join(remaining)}")
    graph = {key: ticket["blockers"] for key, ticket in tickets.items()}
    TopologicalSorter(graph).prepare()
    for number, deps in graph.items():
        if len(deps) != len(set(deps)):
            raise ValueError(f"{number} has duplicate blockers")
        for dep in deps:
            if dep not in tickets:
                raise ValueError(f"{number} has unknown blocker {dep}")
            if (
                tickets[number]["state"] in _ACTIVE
                and tickets[dep]["state"] != "verified"
            ):
                raise ValueError(f"{number} depends on unverified ticket {dep}")
    return list(tickets.values())


def read_tracker(root: Path, feature: str = "quality-loop") -> list[_Ticket]:
    """Return tickets in file order, or raise ValueError for an invalid tracker."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", feature):
        raise ValueError("expected a single feature name")
    try:
        root = root.resolve()
        return _load(root, root / ".scratch" / feature)
    except (OSError, RuntimeError) as exc:
        raise ValueError(f"invalid tracker path: {exc}") from exc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--feature", default="quality-loop")
    args = parser.parse_args()
    try:
        tickets = read_tracker(args.root, args.feature)
    except ValueError as exc:
        parser.error(str(exc))
    for ticket in tickets:
        print(f"{ticket['id']} {ticket['state']} {ticket['title']}")


if __name__ == "__main__":
    main()
