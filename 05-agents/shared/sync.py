"""Copy shared/ade_common.py into every service, or check the copies (--check, used by CI)."""

import argparse
import sys
from pathlib import Path

AGENTS = Path(__file__).resolve().parents[1]
SOURCE = AGENTS / "shared" / "ade_common.py"
SERVICES = [
    "meeting-processor",
    "requirements-agent",
    "architecture-agent",
    "devops-brain",
    "documents-agent",
]


def copies() -> list[Path]:
    return [AGENTS / service / "app" / "core" / "ade_common.py" for service in SERVICES]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if any copy differs")
    args = parser.parse_args()
    source = SOURCE.read_bytes()
    stale = [path for path in copies() if not path.exists() or path.read_bytes() != source]
    if args.check:
        for path in stale:
            print(f"out of date: {path.relative_to(AGENTS)} (run python 05-agents/shared/sync.py)")
        return 1 if stale else 0
    for path in stale:
        path.write_bytes(source)
        print(f"updated {path.relative_to(AGENTS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
