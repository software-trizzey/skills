#!/usr/bin/env python3
"""Build the QA report block for a PR's Demo section from ledger.json.

Usage: build_demo.py <ledger.json> [--body live-body.md]

The block is visual: one item per outcome in the ledger's "demo" list, each
a short sentence labelled with its test plan steps and followed by its
annotated media, if it has any. Shots not used there, the observations of steps
without shots, substitute notes and reviewer notes go in one collapsed "More
evidence" row at the end. Annotated files written by
annotate.py (<stem>.annotated<ext>) replace their originals in the block.

Writes <workdir>/demo.md, the block alone. With --body, also writes
<workdir>/body.md: the live PR body with the block spliced into its Demo
section. Both sit next to the ledger so the ./shots/ paths resolve when
`gh pr edit --body-file body.md --attach ...` uploads them.

Exits 2 without writing anything if a step isn't a pass, a pass has no
"observed" evidence, a demo item covers a step that didn't pass, a media file is
missing, the --body file is zero bytes (a failed fetch), or there are more than
50 files to attach (gh's limit per command). A
step the user chose to skip may have status "skipped" with a "reason". If every
step was skipped, no demo items are needed and the report says so.

On success prints JSON with the written paths and the --attach arguments.
"""

import argparse
import json
import re
import sys
from pathlib import Path

START = "<!-- qa-report:start -->"
END = "<!-- qa-report:end -->"
MAX_ATTACHMENTS = 50
DEMO_HEADING = re.compile(r"## Demo:?\s*$", re.I)
SECTION_HEADING = re.compile(r"##? ")
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")


def resolved(base, file):
    path = Path(file)
    annotated = path.with_name(f"{path.stem}.annotated{path.suffix}")
    return str(annotated) if (base / annotated).is_file() else file


def shots_by_file(ledger):
    found = {}
    for step in ledger.get("steps") or []:
        for shot in step.get("shots") or []:
            if shot.get("file"):
                found[shot["file"]] = shot
    return found


def demo_files(ledger):
    return [f for item in ledger.get("demo") or [] for f in item.get("media") or []]


def evidence(ledger):
    used = set(demo_files(ledger))
    return [
        (step, shot)
        for step in ledger.get("steps") or []
        for shot in step.get("shots") or []
        if shot.get("file") and shot["file"] not in used
    ]


def attachments(base, ledger):
    files = demo_files(ledger) + [shot["file"] for _, shot in evidence(ledger)]
    return [resolved(base, f) for f in dict.fromkeys(files)]


def observations(step):
    return [" ".join(str(o).split()) for o in step.get("observed") or [] if str(o).strip()]


def validate(ledger, base):
    problems = []
    steps = ledger.get("steps") or []
    demo = ledger.get("demo") or []
    if not steps:
        problems.append("ledger has no steps")
    passed = {s.get("n") for s in steps if s.get("status") == "pass"}
    if passed and not demo:
        problems.append("ledger has no demo items")
    for step in steps:
        n = step.get("n", "?")
        status = step.get("status")
        if status == "skipped":
            if not step.get("reason"):
                problems.append(f"step {n}: skipped without a reason")
            continue
        if status != "pass":
            problems.append(f"step {n}: status is {status!r}, not 'pass'")
        elif not observations(step):
            problems.append(f"step {n}: passed without any observed evidence")
        for shot in step.get("shots") or []:
            if not shot.get("file") or not (base / shot["file"]).is_file():
                problems.append(f"step {n}: missing screenshot {shot.get('file')!r}")
    for i, item in enumerate(demo, 1):
        if not item.get("outcome"):
            problems.append(f"demo item {i}: no outcome")
        if not item.get("steps"):
            problems.append(f"demo item {i}: no steps")
        for n in item.get("steps") or []:
            if n not in passed:
                problems.append(f"demo item {i}: covers step {n}, which didn't pass")
        for f in item.get("media") or []:
            if not (base / f).is_file():
                problems.append(f"demo item {i}: missing media {f!r}")
    if not problems:
        count = len(attachments(base, ledger))
        if count > MAX_ATTACHMENTS:
            problems.append(f"{count} files to attach, more than gh's {MAX_ATTACHMENTS} per command")
    return problems


def step_label(numbers):
    numbers = sorted(set(numbers))
    if not numbers:
        return ""
    if len(numbers) == 1:
        return f"Step {numbers[0]}"
    if numbers == list(range(numbers[0], numbers[-1] + 1)):
        return f"Steps {numbers[0]}–{numbers[-1]}"
    return "Steps " + ", ".join(str(n) for n in numbers)


def image(base, file, alt):
    alt = " ".join(str(alt).split()).replace("[", "(").replace("]", ")")
    return f"![{alt}](./{resolved(base, file)})"


def render_item(base, item, shots):
    label = step_label(item.get("steps") or [])
    lead = f"**{label}.** " if label else ""
    lines = [f"{lead}{item['outcome']}"]
    for f in item.get("media") or []:
        shot = shots.get(f, {})
        lines.append(image(base, f, shot.get("alt") or shot.get("caption") or item["outcome"]))
    return "\n".join(lines)


def render_evidence(base, ledger):
    rows = evidence(ledger)
    steps = ledger.get("steps") or []
    observed = [(s["n"], o) for s in steps if s.get("status") == "pass" and not s.get("shots") for o in observations(s)]
    hows = [(s["n"], s["how"]) for s in steps if s.get("how")]
    skipped = [(s["n"], s["reason"]) for s in steps if s.get("status") == "skipped"]
    notes = ledger.get("notes") or []
    if not (rows or observed or hows or skipped or notes):
        return None
    numbers = {step["n"] for step, _ in rows} | {n for n, _ in observed + hows} | {n for n, _ in skipped}
    summary = "More evidence" + (f" ({step_label(numbers).lower()})" if numbers else "")
    parts = [f"<details>\n<summary>{summary}</summary>"]
    for step, shot in rows:
        caption = shot.get("caption") or ""
        parts.append(f"**{step_label([step['n']])}.** {caption}\n{image(base, shot['file'], shot.get('alt') or caption)}")
    lines = [f"- Step {n}: {text}" for n, text in observed]
    lines += [f"- Step {n}, how it was run: {how}" for n, how in hows]
    lines += [f"- Step {n} was skipped: {reason}" for n, reason in skipped]
    lines += [" ".join(f"- {x.get('lead', '')} {x.get('text', '')}".split()) for x in notes]
    if lines:
        parts.append("\n".join(lines))
    parts.append("</details>")
    return "\n\n".join(parts)


def render(base, ledger):
    shots = shots_by_file(ledger)
    items = [render_item(base, item, shots) for item in ledger.get("demo") or []]
    parts = [START, *(items or ["No steps were verified: every step in the plan was skipped."])]
    more = render_evidence(base, ledger)
    if more:
        parts.append(more)
    parts.append(END)
    return "\n\n".join(parts) + "\n"


def lines_outside_code(body):
    """Yield (offset, line) for each line that isn't in a fenced code block."""
    fence = None
    offset = 0
    for line in body.splitlines(keepends=True):
        match = FENCE.match(line)
        if fence:
            if match and match[1].startswith(fence) and not match[2].strip():
                fence = None
        elif match:
            fence = match[1]
        else:
            yield offset, line
        offset += len(line)


def existing_block(lines):
    start = None
    for offset, line in lines:
        if line.strip() == START:
            start = offset
        elif line.strip() == END and start is not None:
            return start, offset + len(line.rstrip("\n"))
    return None


def splice(body, block):
    lines = list(lines_outside_code(body))
    block = block.rstrip("\n")
    span = existing_block(lines)
    if span:
        return body[: span[0]] + block + body[span[1]:]
    demo = next((offset for offset, line in lines if DEMO_HEADING.match(line)), None)
    if demo is None:
        return body.rstrip() + "\n\n## Demo\n\n" + block + "\n"
    cut = next((offset for offset, line in lines if offset > demo and SECTION_HEADING.match(line)), len(body))
    return body[:cut].rstrip() + "\n\n" + block + "\n\n" + body[cut:]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ledger")
    parser.add_argument("--body")
    args = parser.parse_args()

    ledger_path = Path(args.ledger).resolve()
    base = ledger_path.parent
    ledger = json.loads(ledger_path.read_text())

    problems = validate(ledger, base)
    # gh prints a newline even for an empty PR body, so zero bytes means the fetch failed.
    if args.body and not Path(args.body).stat().st_size:
        problems.append(f"{args.body} is empty: fetch the PR body again")
    if problems:
        print("Not building the report:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        sys.exit(2)

    block = render(base, ledger)
    demo_path = base / "demo.md"
    demo_path.write_text(block)
    result = {"demo": str(demo_path), "attach": [f"./{f}" for f in attachments(base, ledger)]}
    if args.body:
        body_path = base / "body.md"
        body_path.write_text(splice(Path(args.body).read_text(), block))
        result["body"] = str(body_path)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
