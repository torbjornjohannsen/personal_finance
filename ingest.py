import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

CATEGORIES = ["Income", "Groceries", "Transport", "Entertainment", "Business", "Misc", "Bills"]
NOISE_WORDS = {"overført", "overførsel", "mobilepay", "til", "fra", "nota"}
HISTORY_FILE = Path(__file__).parent / "data" / "history.csv"

MONTH_MAP = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "maj": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "okt": 10, "nov": 11, "dec": 12,
}


def parse_amount(s):
    # Danish format: "9.709,00" -> 9709.00, "-288,15" -> -288.15
    return float(s.strip().replace(".", "").replace(",", "."))


def extract_identifier(description):
    words = description.split()
    kept = []
    for word in words:
        clean = word.rstrip(",.;:")
        if clean.lower() not in NOISE_WORDS and clean:
            kept.append(clean)
        if len(kept) == 2:
            break
    return " ".join(kept) if kept else description


def parse_csv(csv_path):
    groups = defaultdict(float)
    with open(csv_path, encoding="utf-8") as f:
        for line in f:
            fields = line.rstrip("\n").split(";")
            if len(fields) < 5:
                continue
            description = fields[1].strip() or fields[0].strip()
            amount_str = fields[4].strip()
            if not description or not amount_str:
                continue
            try:
                amount = parse_amount(amount_str)
            except ValueError:
                continue
            groups[extract_identifier(description)] += amount
    return groups


def detect_period(filename):
    m = re.search(r"(\d{4})-([a-zA-Z]{3})", filename)
    if m:
        year, mon = m.groups()
        month = MONTH_MAP.get(mon.lower())
        if month:
            return f"{year}-{month:02d}"
    return None


def match_category(raw):
    """Return matched category name, 'discard', or None if ambiguous/unknown."""
    options = CATEGORIES + ["discard"]
    matches = [o for o in options if o.lower().startswith(raw.lower())]
    return matches[0] if len(matches) == 1 else None


def prompt_categories(groups):
    results = defaultdict(float)
    cats = "  ".join(c.lower()[:2] + "=" + c for c in CATEGORIES)
    print(f"\n{cats}  d=discard\n")

    for ident, total in sorted(groups.items(), key=lambda x: x[1]):
        while True:
            raw = input(f"  {ident}: {total:+.2f}  > ").strip()
            matched = match_category(raw)
            if matched == "discard":
                break
            if matched in CATEGORIES:
                results[matched] += total
                break
            print(f"    No unique match — try more characters")

    return results


def append_history(results, period):
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    write_header = not HISTORY_FILE.exists()
    with open(HISTORY_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        if write_header:
            writer.writerow(["period"] + CATEGORIES)
        writer.writerow([period] + [f"{results.get(cat, 0):.2f}" for cat in CATEGORIES])


def main():
    if len(sys.argv) < 2:
        print("Usage: python ingest.py <csv_file>")
        sys.exit(1)

    csv_path = Path(sys.argv[1])
    period = detect_period(csv_path.name)
    if period:
        print(f"Period: {period}")
    else:
        period = input("Enter period (YYYY-MM): ").strip()

    groups = parse_csv(csv_path)
    results = prompt_categories(groups)
    append_history(results, period)

    print(f"\nSaved to {HISTORY_FILE}")
    for cat in CATEGORIES:
        total = results.get(cat, 0)
        if total:
            print(f"  {cat}: {total:+.2f}")


if __name__ == "__main__":
    main()
