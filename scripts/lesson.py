"""Record private task lessons; explicitly promote reviewed, reusable notes."""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import uuid
from common import state_dir, save_json
from privacy import findings

FIELDS = ("title", "sdk_version", "symptom", "reproduction", "fix", "evidence", "limits")
ROOT = Path(__file__).resolve().parents[1]


def record(values, state=None):
    if any(not isinstance(values.get(k), str) or not values[k].strip() for k in FIELDS):
        raise ValueError("All lesson fields are required")
    if any(len(values[k]) > 8000 for k in FIELDS):
        raise ValueError("Lesson field too long")
    uid = uuid.uuid4().hex
    note = {"id": uid, "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(), **values}
    destination = (Path(state) if state else state_dir()) / "lessons" / (uid + ".json")
    save_json(destination, note)
    return uid


def promote(uid, reviewed, state=None, root=None):
    if not reviewed:
        raise ValueError("Explicit public review required")
    if not re.fullmatch(r"[a-f0-9]{32}", uid):
        raise ValueError("Invalid lesson ID")
    source = (Path(state) if state else state_dir()) / "lessons" / (uid + ".json")
    if source.is_symlink() or source.stat().st_size > 64000:
        raise ValueError("Unsafe private lesson source")
    note = json.loads(source.read_text())
    if any(not isinstance(note.get(k), str) or not note[k].strip() for k in FIELDS):
        raise ValueError("Malformed lesson")
    text = "# " + note["title"].replace("\n", " ") + "\n\n"
    for k in FIELDS[1:]:
        text += "## " + k.replace("_", " ").title() + "\n\n" + note[k] + "\n\n"
    issues = findings(text)
    if issues:
        raise ValueError("Public privacy scan rejected: " + ", ".join(issues))
    dest = (Path(root) if root else ROOT) / "references/lessons" / (uid + ".md")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("x") as f:
        f.write(text.rstrip() + "\n")
    return str(dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("record")
    for field in FIELDS:
        p.add_argument("--" + field.replace("_", "-"), required=True)
    p = sub.add_parser("promote")
    p.add_argument("id")
    p.add_argument("--reviewed-public", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "record":
            print(json.dumps({"id": record({k: getattr(args, k) for k in FIELDS}), "visibility": "private"}))
        else:
            print(json.dumps({"candidate": promote(args.id, args.reviewed_public), "committed": False}))
    except (ValueError, OSError, json.JSONDecodeError) as e:
        raise SystemExit(str(e))


if __name__ == "__main__":
    main()
