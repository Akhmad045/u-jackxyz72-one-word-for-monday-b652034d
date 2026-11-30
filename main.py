#!/usr/bin/env python3
"""One Word for Monday: Brightday.

An entry for the make.fun bounty of the same name. The program carries a
single word put forward as the new name of Monday and writes it to
/output/entry.txt, where the house judge reads it.

Why Brightday: a weekday name has to look printed on a calendar, and the
"-day" ending does that work at a glance — it sits beside Tuesday and
Wednesday without asking for an explanation. It is brisk rather than
gloomy: bright is the first morning feeling of a working week, the
lights coming on and the week starting, not the dread the old name
carries. It is one breath to say and one hearing to remember, and it
drops into any sentence Monday fits: "See you on Brightday", "Brightday
morning", "next Brightday". Nothing about it needs a pitch, which is
the point — a name for a day should just be a name.
"""

import argparse
import hashlib
import sys
import tempfile
from pathlib import Path

WORD = "Brightday"
OUTFILE = Path("/output/entry.txt")
MIN_CHARS = 1
MAX_CHARS = 20
HIDDEN = ("\u200b", "\u200c", "\u200d", "\ufeff")


def word() -> str:
    """The replacement name for Monday, exactly as submitted."""
    return WORD


def check(text: str) -> list[str]:
    """Every way `text` breaks the bounty gate; empty means it passes.

    The gate in RULES.txt: /output/entry.txt is UTF-8 text of 1 to 20
    characters, not only white space. A name for a day is also one word,
    so a space, a line break, a tab, a control character or an invisible
    format character fails it here too, before the file is ever written.
    """
    problems: list[str] = []
    if not text.strip():
        problems.append("entry is empty or only whitespace")
    if len(text) < MIN_CHARS or len(text) > MAX_CHARS:
        problems.append(
            f"entry is {len(text)} characters, outside {MIN_CHARS}-{MAX_CHARS}"
        )
    if text != text.strip():
        problems.append("entry has leading or trailing whitespace")
    if any(ch.isspace() for ch in text):
        problems.append("entry must be a single word with no spaces")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        problems.append("entry contains control characters")
    if any(ch in HIDDEN for ch in text):
        problems.append("entry contains invisible Unicode format characters")
    return problems


def write_entry(text: str, path: Path = OUTFILE) -> Path:
    """Write `text` to `path`, refusing anything that fails the gate.

    The file holds the word alone, with no trailing newline: what the
    judge reads is exactly the word, byte for byte. After writing, the
    bytes are read back and compared, so a short or partial write is
    caught here instead of reaching the judge as a corrupted entry.
    """
    faults = check(text)
    if faults:
        raise ValueError("invalid entry: " + "; ".join(faults))
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = text.encode("utf-8")
    path.write_bytes(raw)
    if path.read_bytes() != raw:
        raise OSError(f"write to {path} did not round-trip byte-identically")
    return path


def describe(text: str) -> str:
    """Chars, bytes, sha256 and the gate verdict for `text`, on one line."""
    raw = text.encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    faults = check(text)
    verdict = "OK" if not faults else "FAIL: " + "; ".join(faults)
    return f"chars={len(text)} bytes={len(raw)} sha256={digest} gate={verdict}"


def self_test() -> int:
    """Prove the entry passes and the gate refuses everything invalid."""
    errors: list[str] = []
    if check(word()):
        errors.append(f"entry fails its own gate: {check(word())}")
    with tempfile.TemporaryDirectory() as tmp:
        trial = Path(tmp) / "entry.txt"
        write_entry(word(), trial)
        if trial.read_bytes() != word().encode("utf-8"):
            errors.append("round-trip mismatch: file bytes differ from the word")
        for bad_text in ("two words", "bad\nword"):
            try:
                write_entry(bad_text, Path(tmp) / "bad.txt")
                errors.append(f"write_entry accepted {bad_text!r} instead of refusing it")
            except ValueError:
                pass
    probes: list[tuple[str, str, bool]] = [
        ("empty", "", False),
        ("spaces only", "   ", False),
        ("21 chars", "x" * 21, False),
        ("two words", "two words", False),
        ("padded", " padded ", False),
        ("tab inside", "tab\there", False),
        ("line break", "line\nbreak", False),
        ("bell char", "bell\x07", False),
        ("zero-width space", "zero\u200bwidth", False),
        ("BOM prefix", "\ufeffbom", False),
        ("one char", "x", True),
        ("20 chars", "y" * 20, True),
        ("the word itself", "Brightday", True),
    ]
    for label, probe, should_pass in probes:
        passed = not check(probe)
        if passed != should_pass:
            errors.append(
                f"probe {label}: expected {'pass' if should_pass else 'fail'}, "
                f"got {'pass' if passed else 'fail'}"
            )
    if errors:
        for error in errors:
            print("FAIL:", error, file=sys.stderr)
        return 1
    print("self-test OK:", describe(word()))
    return 0


def main(argv: list[str] | None = None) -> int:
    """Write the word, or run --self-test / --info instead."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="gate checks, boundary probes and a write round-trip",
    )
    parser.add_argument(
        "--info",
        action="store_true",
        help="print chars, bytes, sha256 and the gate verdict",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=OUTFILE,
        help="where to write the entry (default /output/entry.txt)",
    )
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.info:
        print(describe(word()))
        return 0
    faults = check(word())
    if faults:
        print("refusing to write an invalid entry:", "; ".join(faults), file=sys.stderr)
        return 1
    write_entry(word(), args.output)
    print("wrote", args.output, describe(word()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
