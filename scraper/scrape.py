"""Download the public Best Practices catalog from NITI for States."""

import argparse
from ast import literal_eval
import csv
from datetime import date, datetime, timezone
import json
from io import StringIO
import logging
from pathlib import Path
import re
import sqlite3
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
ORIGIN = "https://www.nitiforstates.gov.in"
USER_AGENT = "SectorSetu/1.0 (public NITI for States catalog; Python scraper)"
PAGE_SIZE = 160
DETAIL_BATCH_SIZE = 24
DELAY = 1.5

SECTORS = {
    "agriculture": "Agriculture & Allied Services",
    "education": "Education",
    "energy": "Energy",
    "health": "Health & Nutrition",
    "skilling": "Skilling Livelihoods & Labour Welfare",
    "manufacturing": "Manufacturing",
    "msme": "MSME",
    "tourism": "Tourism",
    "urbanization": "Urbanization",
    "water": "Water & WASH",
    "multiple-sectors": "Multiple Sectors",
}

# These labels follow the order of sections on the source detail page.
DETAIL_SECTIONS = {
    "background_context": "Background",
    "problem_statement": "Problem Statement and Baseline Indicators",
    "best_practices": "Best Practice",
    "project_outcomes": "Beneficiaries and Impact",
    "key_takeaways": "Key Learnings and Takeaways",
    "implementation": "Implementation Challenges Faced and how they were addressed",
    "project_duration": "Duration of the Project",
    "funding_arrangements": "Funding for Project",
    "award": "Awards and Recognition",
}


class CatalogClient:
    """Keep all source requests serial, spaced, and subject to robots rules."""

    def __init__(self):
        self.last_request = 0.0
        self.delay = DELAY
        self.robots = RobotFileParser()

    def read(self, path, form=None, check_robots=True, retries=3):
        url = ORIGIN + path
        if check_robots and not self.robots.can_fetch(USER_AGENT, url):
            raise RuntimeError(f"robots.txt disallows {path}")

        headers = {"User-Agent": USER_AGENT, "Accept": "application/json, text/plain, text/csv"}
        body = None
        if form is not None:
            body = urlencode(form).encode()
            headers.update({
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "Origin": ORIGIN,
                "Referer": ORIGIN + "/best-practice-explore",
                "X-Requested-With": "XMLHttpRequest",
            })
        request = Request(url, data=body, headers=headers)

        for attempt in range(retries + 1):
            time.sleep(max(0, self.delay - (time.monotonic() - self.last_request)))
            retry_after = ""
            try:
                with urlopen(request, timeout=35) as response:
                    return response.read().decode("utf-8-sig")
            except HTTPError as error:
                if error.code not in {429, 500, 502, 503, 504} or attempt == retries:
                    raise
                retry_after = error.headers.get("Retry-After", "")
                logging.warning("HTTP %s on %s", error.code, path.split("?")[0])
            except (URLError, TimeoutError) as error:
                if attempt == retries:
                    raise
                logging.warning("Network error on %s: %s", path.split("?")[0], error)
            finally:
                self.last_request = time.monotonic()

            wait = max(2 ** (attempt + 1), int(retry_after) if retry_after.isdecimal() else 0)
            logging.info("Retrying in %s seconds", wait)
            time.sleep(wait)

    def check_robots(self):
        try:
            text = self.read("/robots.txt", check_robots=False)
        except HTTPError as error:
            if error.code not in {404, 410}:
                raise
            logging.info("robots.txt returned HTTP %s", error.code)
            text = ""
        self.robots.parse(text.splitlines())
        crawl_delay = self.robots.crawl_delay(USER_AGENT)
        request_rate = self.robots.request_rate(USER_AGENT)
        if crawl_delay:
            self.delay = max(self.delay, crawl_delay)
        if request_rate and request_rate.requests:
            self.delay = max(self.delay, request_rate.seconds / request_rate.requests)

    def page(self, sector, offset):
        query = {
            "index": "best_practices",
            "query": "",
            "page_size": PAGE_SIZE,
            "offset": offset,
            "filter": {"sector": [sector]},
        }
        return json.loads(self.read("/search_resources", {"data": json.dumps(query)}))

    def details(self, endpoint, ids, retries=1):
        params = [("id", record_id) for record_id in ids] + [("_limit", len(ids))]
        try:
            rows = json.loads(self.read(endpoint + "?" + urlencode(params), retries=retries))
        except HTTPError as error:
            if error.code != 500 or endpoint != "/bestpractices_detailedcases":
                raise
            # Some case records contain byte strings the source cannot serialize as JSON.
            logging.info("Trying CSV for %s detail records after the source returned HTTP 500", len(ids))
            csv_params = params + [("_format", "csv")]
            raw_csv = self.read(endpoint + "?" + urlencode(csv_params), retries=retries)
            rows = [
                {key: decode_source_text(value) for key, value in row.items()}
                for row in csv.DictReader(StringIO(raw_csv, newline=""))
            ]
        if not isinstance(rows, list):
            raise ValueError("The detail endpoint returned an unexpected response.")
        return {str(row["id"]): row for row in rows}


def decode_source_text(value):
    """Decode source text represented as a byte-string literal by the CSV exporter."""
    if not isinstance(value, str) or not value.startswith(("b'", 'b"')):
        return value
    try:
        decoded = literal_eval(value)
    except (SyntaxError, ValueError):
        return value
    if not isinstance(decoded, bytes):
        return value
    try:
        return decoded.decode("utf-8")
    except UnicodeDecodeError:
        # Older source records use Windows-1252 punctuation.
        return decoded.decode("cp1252")


def open_checkpoint():
    """Save a completed page and its next offset in the same transaction."""
    db = sqlite3.connect(DATA / "checkpoint.sqlite3")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS progress (
            sector TEXT PRIMARY KEY, next_offset INTEGER, total INTEGER, complete INTEGER
        );
        CREATE TABLE IF NOT EXISTS refresh_runs (scope TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS records (
            sector TEXT, source_url TEXT, payload TEXT, PRIMARY KEY (sector, source_url)
        );
    """)
    return db


def read_detail_batch(client, endpoint, ids, retries=1):
    """A broken detail row can fail an entire batch. Split to recover the rest."""
    try:
        rows = client.details(endpoint, ids, retries=retries)
    except HTTPError as error:
        if error.code not in {404, 500}:
            raise
        if len(ids) == 1:
            return {}
        middle = len(ids) // 2
        rows = read_detail_batch(client, endpoint, ids[:middle], retries=0)
        rows.update(read_detail_batch(client, endpoint, ids[middle:], retries=0))
    return rows


def get_details(client, rows):
    rich_ids = [str(row["id"]) for row in rows if row.get("detailed") == "y"]
    basic_ids = [
        str(row["id"]) for row in rows
        if row.get("detailed") != "y" and not row.get("description")
    ]
    details = {}
    for start in range(0, len(rich_ids), DETAIL_BATCH_SIZE):
        batch = rich_ids[start:start + DETAIL_BATCH_SIZE]
        details.update(read_detail_batch(client, "/bestpractices_detailedcases", batch))
    for record_id in rich_ids:
        if record_id in details:
            continue
        alternate = read_detail_batch(client, "/best_practices_detail_data", [record_id], retries=0)
        if alternate:
            details.update(alternate)
        else:
            logging.warning("Full case-study text unavailable for %s", record_id)
            basic_ids.append(record_id)
    for start in range(0, len(basic_ids), DETAIL_BATCH_SIZE):
        batch = basic_ids[start:start + DETAIL_BATCH_SIZE]
        details.update(read_detail_batch(client, "/bestpractices_usecases_all", batch))
        for record_id in batch:
            if record_id not in details:
                logging.warning("Details unavailable for %s; keeping the public listing text", record_id)
    return details


def source_year(row, detail):
    """Read a source year or the year from a publication/completion date."""
    for value in (detail.get("yop"), row.get("date"), detail.get("date_of_completion")):
        text = str(value)
        if re.fullmatch(r"(?:18|19|20)\d{2}", text):
            return int(text)
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:T.*)?", text):
            try:
                return date.fromisoformat(text[:10]).year
            except ValueError:
                continue
        if re.fullmatch(r"-?\d{12,13}", text):
            return datetime.fromtimestamp(int(text) / 1000, timezone.utc).year
    return None


def make_record(row, detail, scraped_at):
    record_id = str(row["id"])
    tags = []
    for key in ("horizontal_1", "horizontal_2", "horizontal_3", "horizontals"):
        value = detail.get(key) or row.get(key) or ""
        values = value.split(",") if isinstance(value, str) else value
        for tag in values:
            tag = tag.strip()
            if tag and tag not in tags:
                tags.append(tag)

    summary = detail.get("brief_description") or row.get("description") or ""
    description = [summary] if summary else []
    for key, label in DETAIL_SECTIONS.items():
        text = detail.get(key)
        if isinstance(text, str) and text.strip():
            description.extend([label, text])

    return {
        "id": record_id,
        "title": detail.get("name") or row["name"],
        "sector": row["sector"],
        "themes": tags,
        "state_or_ut": detail.get("state") or row.get("state") or None,
        "summary": summary,
        "full_description": "\n\n".join(description),
        "year": source_year(row, detail),
        "source_url": f"{ORIGIN}/best-practice-detail?id={record_id}",
        "scraped_at": scraped_at,
    }


def prepare_refresh(db, scope, sectors):
    """Reset completed sectors once, even when a refresh needs several runs."""
    with db:
        prior = db.execute("SELECT 1 FROM refresh_runs WHERE scope = ?", (scope,)).fetchone()
        if prior:
            return
        for sector in sectors:
            db.execute("""
                DELETE FROM records WHERE sector IN
                    (SELECT sector FROM progress WHERE sector = ? AND complete = 1)
            """, (sector,))
            db.execute("DELETE FROM progress WHERE sector = ? AND complete = 1", (sector,))
        db.execute("INSERT INTO refresh_runs VALUES (?)", (scope,))


def scrape_sector(client, db, sector):
    entry = db.execute(
        "SELECT next_offset, total, complete FROM progress WHERE sector = ?", (sector,)
    ).fetchone()
    if entry and entry[2]:
        logging.info("%s already complete (%s records)", sector, entry[1])
        return

    offset, previous_total = entry[:2] if entry else (0, None)
    if offset:
        logging.info("Resuming %s at offset %s", sector, offset)

    while True:
        response = client.page(sector, offset)
        rows = response["result"]["best_practices"]
        total = response["total"]
        if response["offset"] != offset or not isinstance(total, int) or total <= 0:
            raise ValueError(f"Unexpected pagination data for {sector}")
        if previous_total is not None and previous_total != total:
            with db:
                db.execute("DELETE FROM records WHERE sector = ?", (sector,))
                db.execute("DELETE FROM progress WHERE sector = ?", (sector,))
            raise ValueError(f"{sector} changed during the scrape. Rerun to scan it again.")
        expected = min(response["page_size"], total - offset)
        if expected <= 0 or len(rows) != expected:
            raise ValueError(f"Expected {expected} rows at offset {offset}, got {len(rows)}")
        if any(row.get("sector") != sector or row.get("access_level") != "public" for row in rows):
            raise ValueError(f"The response included unexpected rows for {sector}")

        details = get_details(client, rows)
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        records = [make_record(row, details.get(str(row["id"]), {}), timestamp) for row in rows]
        next_offset = offset + len(rows)
        complete = next_offset == total
        with db:
            db.executemany(
                "INSERT OR REPLACE INTO records VALUES (?, ?, ?)",
                [(sector, r["source_url"], json.dumps(r, ensure_ascii=False)) for r in records],
            )
            seen = db.execute(
                "SELECT count(*) FROM records WHERE sector = ?", (sector,)
            ).fetchone()[0]
            db.execute(
                "INSERT OR REPLACE INTO progress VALUES (?, ?, ?, ?)",
                (sector, next_offset, total, complete and seen == total),
            )
            if complete and seen != total:
                db.execute("DELETE FROM records WHERE sector = ?", (sector,))
                db.execute("DELETE FROM progress WHERE sector = ?", (sector,))

        logging.info("%s: %s/%s rows fetched, %s unique", sector, next_offset, total, seen)
        if complete:
            if seen != total:
                raise ValueError(f"Pagination repeated records in {sector}. Rerun to scan it again.")
            return
        offset, previous_total = next_offset, total


def atomic_write(path, text):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(text, encoding="utf-8")
    temp.replace(path)


def export_catalog(db):
    output = DATA / "initiatives.json"
    completed = {sector for (sector,) in db.execute("SELECT sector FROM progress WHERE complete = 1")}
    records = {}
    if output.exists():
        # A one-sector run should keep the last published data for other sectors.
        records = {
            row["source_url"]: row for row in json.loads(output.read_text(encoding="utf-8"))
            if row["sector"] not in completed
        }
    for (payload,) in db.execute("""
        SELECT payload FROM records JOIN progress USING (sector)
        WHERE complete = 1 ORDER BY sector, source_url
    """):
        record = json.loads(payload)
        records[record["source_url"]] = record

    ordered = sorted(records.values(), key=lambda row: (row["sector"], row["title"].casefold()))
    catalog = json.dumps(ordered, ensure_ascii=False, indent=2)
    atomic_write(output, catalog + "\n")
    # A classic script also works when index.html opens from a file:// URL.
    local_script = "window.sectorSetuCatalog = " + json.dumps(ordered, ensure_ascii=True) + ";\n"
    atomic_write(ROOT / "site" / "local-catalog.js", local_script)
    logging.info("Exported %s unique records", len(ordered))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sector", choices=SECTORS, help="scrape just one sector")
    parser.add_argument("--refresh", action="store_true", help="rescan completed sectors and resume unfinished ones")
    args = parser.parse_args()

    DATA.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(DATA / "scrape.log", encoding="utf-8")],
    )
    selected = [SECTORS[args.sector]] if args.sector else SECTORS.values()
    # Hold a separate database lock so two scraper processes cannot share a run.
    with sqlite3.connect(DATA / "scrape-lock.sqlite3", timeout=0) as lock:
        try:
            lock.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError:
            logging.error("Another scrape is running.")
            return 1

        db = open_checkpoint()
        try:
            client = CatalogClient()
            client.check_robots()
            if args.refresh:
                prepare_refresh(db, args.sector or "all", selected)
            for sector in selected:
                scrape_sector(client, db, sector)
            export_catalog(db)
            complete = {sector for (sector,) in db.execute("SELECT sector FROM progress WHERE complete = 1")}
            with db:
                for (scope,) in db.execute("SELECT scope FROM refresh_runs").fetchall():
                    scope_sectors = SECTORS.values() if scope == "all" else [SECTORS[scope]]
                    if complete.issuperset(scope_sectors):
                        db.execute("DELETE FROM refresh_runs WHERE scope = ?", (scope,))
        except KeyboardInterrupt:
            logging.warning("Stopped. Rerun the same command to resume.")
            return 130
        except (OSError, RuntimeError, ValueError, KeyError, TypeError) as error:
            logging.error("Scrape stopped: %s", error)
            return 1
        finally:
            db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
