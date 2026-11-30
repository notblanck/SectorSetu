"""Print catalog counts and flag missing sectors or invalid records."""

import argparse
from collections import Counter
from datetime import datetime
import json

from scrape import DATA, ORIGIN, SECTORS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sector", choices=SECTORS, help="require only this sector")
    args = parser.parse_args()
    try:
        records = json.loads((DATA / "initiatives.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(f"Could not read data/initiatives.json: {error}")
        return 1
    if not isinstance(records, list):
        print("Expected a JSON list of initiatives.")
        return 1

    counts = Counter()
    links = set()
    errors = 0
    for index, row in enumerate(records, 1):
        try:
            record_id = row["id"]
            url = row["source_url"]
            datetime.fromisoformat(row["scraped_at"])
            assert isinstance(record_id, str) and record_id.isdecimal()
            assert isinstance(row["title"], str) and row["title"].strip()
            assert row["sector"] in SECTORS.values()
            assert row["state_or_ut"] is None or isinstance(row["state_or_ut"], str)
            assert isinstance(row["themes"], list) and all(isinstance(tag, str) for tag in row["themes"])
            assert isinstance(row["summary"], str) and isinstance(row["full_description"], str)
            assert row["year"] is None or isinstance(row["year"], int)
            assert url == f"{ORIGIN}/best-practice-detail?id={record_id}"
            assert url not in links
        except (AssertionError, KeyError, TypeError, ValueError):
            print(f"Invalid or duplicate initiative at record #{index}")
            errors += 1
            continue
        counts[row["sector"]] += 1
        links.add(url)

    required = [SECTORS[args.sector]] if args.sector else SECTORS.values()
    for sector in SECTORS.values():
        count = counts[sector]
        missing = count == 0 and sector in required
        print(f"{sector}: {count:,}" + ("  MISSING" if missing else ""))
        errors += missing
    print(f"Total: {sum(counts.values()):,} unique records")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
