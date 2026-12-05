"""The example groups of examples.yml.

  --family NAME   print the examples of all groups with "cache: NAME"
  --check         fail if an example in examples/ is in no group, or in two

Reads examples.yml as text (no YAML module needed on the runner).
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent


def groups():
    """[(name, cache, [examples])] in the order of examples.yml."""
    out = []
    lines = (HERE / "examples.yml").read_text(encoding="utf-8").splitlines()
    in_examples = False
    for line in lines:
        m = re.match(r"\s*- name: (\S+)$", line)
        if m:
            out.append([m.group(1), None, []])
            in_examples = False
            continue
        if not out:
            continue
        m = re.match(r"\s*cache: (\S+)$", line)
        if m:
            out[-1][1] = m.group(1)
            continue
        if re.match(r"\s*examples: >-$", line):
            in_examples = True
            continue
        m = re.match(r"\s*(examples/\S+)$", line)
        if in_examples and m:
            out[-1][2].append(m.group(1))
        else:
            in_examples = False
    return out


def main():
    gs = groups()
    if sys.argv[1:2] == ["--family"]:
        print(" ".join(e for _, cache, examples in gs if cache == sys.argv[2] for e in examples))
        return 0
    if sys.argv[1:2] == ["--check"]:
        listed = [e for _, _, examples in gs for e in examples]
        present = sorted(p.parent.relative_to(ROOT).as_posix() for p in ROOT.glob("examples/*/platformio.ini"))
        errors = [f"{e} is in no group of examples.yml" for e in present if e not in listed]
        errors += [f"{e} is in {listed.count(e)} groups" for e in sorted(set(listed)) if listed.count(e) > 1]
        errors += [f"{e} does not exist" for e in sorted(set(listed)) if e not in present]
        for e in errors:
            print(f"::error::{e}")
        print(f"{len(present)} examples in {len(gs)} groups" if not errors else f"{len(errors)} problems")
        return 1 if errors else 0
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
