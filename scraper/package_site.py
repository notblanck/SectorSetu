"""Package the static site in dist/ for deployment."""

import argparse
import json
from shutil import copyfile

from scrape import DATA, ROOT, atomic_write


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-text", action="store_true", help="include unaltered record text where republishing is permitted")
    args = parser.parse_args()

    dist = ROOT / "dist"
    (dist / "data").mkdir(parents=True, exist_ok=True)
    for filename in ("index.html", "styles.css", "app.js"):
        copyfile(ROOT / "site" / filename, dist / filename)

    source = DATA / "initiatives.json"
    output = dist / "data" / "initiatives.json"
    if args.include_text:
        copyfile(source, output)
    elif not source.exists():
        copyfile(DATA / "public-index.json", output)
    else:
        # The public index retains identifying facts and links to the original text.
        rows = json.loads(source.read_text(encoding="utf-8"))
        for row in rows:
            row["summary"] = ""
            row["full_description"] = ""
        catalog = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
        atomic_write(output, catalog)
    print("Prepared dist/ with " + ("full text" if args.include_text else "the searchable link index"))


if __name__ == "__main__":
    main()
