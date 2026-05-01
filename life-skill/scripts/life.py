#!/usr/bin/env python3
"""Personal life tracker — Obsidian-backed, iCloud-synced."""

import argparse
import re
import sys
from datetime import date, timedelta
from pathlib import Path

VAULT = Path("/Users/ransomvik/Library/Mobile Documents/iCloud~md~obsidian/Documents/ransomvik")
LIFE = VAULT / "Life"
INBOX = LIFE / "Inbox"
SUBDIRS = {
    "task": LIFE / "tasks",
    "appointment": LIFE / "appointments",
    "pet": LIFE / "pet-health",
}

TYPE_LABEL = {
    "task": "TASK",
    "appointment": "APPT",
    "pet-health": "PET ",
}


def ensure_dirs():
    INBOX.mkdir(parents=True, exist_ok=True)
    for d in SUBDIRS.values():
        d.mkdir(parents=True, exist_ok=True)


def slugify(text):
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    return text[:50].rstrip("-")


def write_note(subdir, title, fm, body=""):
    ensure_dirs()
    slug = slugify(title)
    today = date.today().isoformat()
    path = subdir / f"{today}-{slug}.md"
    i = 1
    while path.exists():
        path = subdir / f"{today}-{slug}-{i}.md"
        i += 1
    lines = ["---"] + [f"{k}: {v}" for k, v in fm.items()] + ["---"]
    if body:
        lines += ["", body]
    path.write_text("\n".join(lines) + "\n")
    return path


def parse_frontmatter(text):
    if not text.startswith("---"):
        return None
    end = text.find("---", 3)
    if end == -1:
        return None
    fm = {}
    for line in text[3:end].strip().splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            fm[k.strip()] = v.strip()
    return fm


def read_all_notes():
    if not LIFE.exists():
        return []
    results = []
    for md in LIFE.rglob("*.md"):
        if INBOX in md.parents or md.parent == INBOX:
            continue
        try:
            fm = parse_frontmatter(md.read_text())
            if fm:
                results.append((md, fm))
        except Exception:
            continue
    return results


def get_due(fm):
    for key in ("due", "date"):
        val = fm.get(key, "")
        if val:
            try:
                return date.fromisoformat(val)
            except ValueError:
                pass
    return None


def fmt_due(due):
    if not due:
        return ""
    today = date.today()
    delta = (due - today).days
    if delta < 0:
        return f" [OVERDUE {abs(delta)}d]"
    if delta == 0:
        return " [TODAY]"
    if delta <= 7:
        return f" [{delta}d]"
    return f" [{due}]"


# ── Commands ──────────────────────────────────────────────────────────────────

def cmd_task(args):
    fm = {
        "type": "task",
        "title": args.title,
        "status": "todo",
        "created": date.today().isoformat(),
    }
    if args.due:
        fm["due"] = args.due
    if args.priority:
        fm["priority"] = args.priority
    path = write_note(SUBDIRS["task"], args.title, fm)
    print(f"Task created: {path.name}")


def cmd_appt(args):
    fm = {
        "type": "appointment",
        "title": args.title,
        "due": args.due,
        "status": "todo",
        "created": date.today().isoformat(),
        "taskSourceType": "taskNotes",
    }
    if args.time:
        fm["time"] = args.time
    if args.location:
        fm["location"] = args.location
    if args.notes:
        fm["notes"] = args.notes
    path = write_note(SUBDIRS["appointment"], args.title, fm)
    print(f"Appointment created: {path.name}")


def cmd_pet(args):
    title = f"{args.pet} - {args.item}"
    fm = {
        "type": "pet-health",
        "title": title,
        "pet": args.pet,
        "item": args.item,
        "status": "todo",
        "created": date.today().isoformat(),
        "taskSourceType": "taskNotes",
    }
    if args.due:
        fm["due"] = args.due
    if args.notes:
        fm["notes"] = args.notes
    path = write_note(SUBDIRS["pet"], title, fm)
    print(f"Pet health entry created: {path.name}")


def cmd_list(args):
    notes = read_all_notes()
    filtered = [
        (p, fm) for p, fm in notes
        if fm.get("status") not in ("done", "cancelled")
        and (not args.type or fm.get("type", "").startswith(args.type))
    ]
    if not filtered:
        print("Nothing found.")
        return
    filtered.sort(key=lambda x: get_due(x[1]) or date.max)
    for path, fm in filtered:
        label = TYPE_LABEL.get(fm.get("type", ""), "NOTE")
        due_tag = fmt_due(get_due(fm))
        print(f"[{label}]{due_tag} {fm.get('title', path.stem)}")
        if fm.get("location"):
            print(f"         @ {fm['location']}")


def cmd_due(args):
    notes = read_all_notes()
    today = date.today()
    cutoff = today + timedelta(days=args.days)
    overdue, upcoming = [], []
    for path, fm in notes:
        if fm.get("status") in ("done", "cancelled"):
            continue
        due = get_due(fm)
        if not due:
            continue
        entry = (due, TYPE_LABEL.get(fm.get("type", ""), "NOTE"), fm.get("title", path.stem))
        if due < today:
            overdue.append(entry)
        elif due <= cutoff:
            upcoming.append(entry)
    if not overdue and not upcoming:
        print(f"Nothing due in the next {args.days} days.")
        return
    if overdue:
        print("OVERDUE:")
        for due, label, title in sorted(overdue):
            print(f"  [{label}] {title}  ({due})")
    if upcoming:
        print(f"\nDUE IN {args.days} DAYS:")
        for due, label, title in sorted(upcoming):
            delta = (due - today).days
            tag = "today" if delta == 0 else f"in {delta}d"
            print(f"  [{label}] {title}  ({tag})")


def cmd_done(args):
    notes = read_all_notes()
    matches = [
        (p, fm) for p, fm in notes
        if args.match in p.name or args.match.lower() in fm.get("title", "").lower()
    ]
    if not matches:
        print(f"No note found matching: {args.match!r}")
        sys.exit(1)
    if len(matches) > 1:
        print("Multiple matches — be more specific:")
        for p, _ in matches:
            print(f"  {p.name}")
        sys.exit(1)
    path, _ = matches[0]
    updated = re.sub(r"^status: (todo|pending)$", "status: done", path.read_text(), flags=re.MULTILINE)
    path.write_text(updated)
    print(f"Done: {path.name}")


def cmd_inbox(args):
    """Show unprocessed mobile Inbox notes."""
    ensure_dirs()
    notes = sorted(INBOX.glob("*.md"))
    if not notes:
        print("Inbox is empty.")
        return
    print(f"Inbox — {len(notes)} note(s):\n")
    for note in notes:
        print(f"  [{note.stem}]")
        for line in note.read_text().strip().splitlines()[:3]:
            print(f"    {line}")
        print()


def cmd_morning(args):
    """Daily digest — stdout can be piped to email."""
    notes = read_all_notes()
    today = date.today()
    overdue, due_today, soon, month = [], [], [], []
    for path, fm in notes:
        if fm.get("status") in ("done", "cancelled"):
            continue
        due = get_due(fm)
        if not due:
            continue
        entry = (due, TYPE_LABEL.get(fm.get("type", ""), "NOTE"), fm.get("title", path.stem))
        if due < today:
            overdue.append(entry)
        elif due == today:
            due_today.append(entry)
        elif due <= today + timedelta(days=7):
            soon.append(entry)
        elif due <= today + timedelta(days=30):
            month.append(entry)

    inbox_count = len(list(INBOX.glob("*.md"))) if INBOX.exists() else 0
    print(f"Life digest — {today.strftime('%A, %B %d')}\n")

    def section(label, items):
        if not items:
            return
        print(f"── {label} ──")
        for due, lbl, title in sorted(items):
            print(f"  [{lbl}] {title}  ({due})")
        print()

    section("OVERDUE", overdue)
    section("TODAY", due_today)
    section("THIS WEEK", soon)
    section("THIS MONTH", month)
    if inbox_count:
        print(f"── INBOX ──\n  {inbox_count} unprocessed note(s) waiting in Obsidian Inbox.\n")
    if not any([overdue, due_today, soon, month, inbox_count]):
        print("All clear — nothing due in the next 30 days.")


# ── Entrypoint ────────────────────────────────────────────────────────────────

def main():
    p = argparse.ArgumentParser(description="Personal life tracker via Obsidian")
    sub = p.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("task", help="Add a task")
    t.add_argument("--title", required=True)
    t.add_argument("--due", metavar="YYYY-MM-DD")
    t.add_argument("--priority", choices=["low", "medium", "high"])

    a = sub.add_parser("appt", help="Add an appointment")
    a.add_argument("--title", required=True)
    a.add_argument("--due", required=True, metavar="YYYY-MM-DD")
    a.add_argument("--time", metavar="HH:MM")
    a.add_argument("--location")
    a.add_argument("--notes")

    pet = sub.add_parser("pet", help="Add a pet health entry")
    pet.add_argument("--pet", required=True)
    pet.add_argument("--item", required=True)
    pet.add_argument("--due", metavar="YYYY-MM-DD")
    pet.add_argument("--notes")

    ls = sub.add_parser("list", help="List pending items")
    ls.add_argument("--type", choices=["task", "appointment", "pet"])

    d = sub.add_parser("due", help="Show items due soon")
    d.add_argument("--days", type=int, default=7)

    dn = sub.add_parser("done", help="Mark an item done")
    dn.add_argument("match", help="Partial filename or title")

    sub.add_parser("inbox", help="Show mobile Inbox notes")
    sub.add_parser("morning", help="Daily digest for email")

    args = p.parse_args()
    {
        "task": cmd_task,
        "appt": cmd_appt,
        "pet": cmd_pet,
        "list": cmd_list,
        "due": cmd_due,
        "done": cmd_done,
        "inbox": cmd_inbox,
        "morning": cmd_morning,
    }[args.cmd](args)


if __name__ == "__main__":
    main()
