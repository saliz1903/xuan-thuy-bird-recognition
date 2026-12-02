from __future__ import annotations

import argparse
import csv
import re
import shutil
import sqlite3
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import requests


DB_PATH = Path(__file__).resolve().parent.parent / "instance" / "database.db"
BACKUP_DIR = DB_PATH.parent

WIKIDATA_API = "https://www.wikidata.org/w/api.php"
WIKIDATA_SPARQL = "https://query.wikidata.org/sparql"
USER_AGENT = "DA2-BirdApp/1.0 (scientific-name-fix; +https://example.invalid)"

# Very lightweight sanity check: Genus species (allow hyphen in species epithet)
BINOMIAL_RE = re.compile(r"^[A-Z][a-z]+\s+[a-z\-]+$")


@dataclass(frozen=True)
class BirdRow:
    id: int
    name_vi: str
    name_en: str
    name_sci: str


@dataclass(frozen=True)
class WikidataMatch:
    qid: str
    taxon_name: str
    label_en: str | None
    rank_qid: str | None


def _qid_from_uri(uri: str) -> str:
    uri = uri.strip()
    if uri.endswith(">") and uri.startswith("<"):
        uri = uri[1:-1]
    if "/entity/" in uri:
        return uri.split("/entity/")[-1]
    return uri.rsplit("/", 1)[-1]


def sparql_batch_lookup(name_ens: list[str], session: requests.Session) -> dict[str, list[WikidataMatch]]:
    # Map from lowercased English label -> list of matches
    wanted = sorted({n.strip().lower() for n in name_ens if n and n.strip()})
    if not wanted:
        return {}

    # Build VALUES list safely (basic escaping for quotes/backslashes)
    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace('"', '\\"')

    values = "\n".join([f'( "{esc(n)}" )' for n in wanted])

    query = f"""
SELECT ?wanted ?item ?taxonName ?rank WHERE {{
  VALUES (?wanted) {{
{values}
  }}
  ?item rdfs:label ?label .
  FILTER(LANG(?label) = 'en')
  FILTER(LCASE(STR(?label)) = ?wanted)
  ?item wdt:P225 ?taxonName .
  OPTIONAL {{ ?item wdt:P105 ?rank . }}
}}
""".strip()

    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/sparql-results+json",
    }
    resp = session.post(
        WIKIDATA_SPARQL,
        data={"query": query},
        headers=headers,
        timeout=45,
    )
    resp.raise_for_status()
    data = resp.json()

    out: dict[str, list[WikidataMatch]] = {k: [] for k in wanted}
    for binding in (data.get("results", {}) or {}).get("bindings", []) or []:
        wanted_val = (binding.get("wanted") or {}).get("value")
        item_uri = (binding.get("item") or {}).get("value")
        taxon = (binding.get("taxonName") or {}).get("value")
        rank_uri = (binding.get("rank") or {}).get("value")

        if not wanted_val or not item_uri or not taxon:
            continue
        qid = _qid_from_uri(item_uri)
        rank_qid = _qid_from_uri(rank_uri) if rank_uri else None
        out.setdefault(wanted_val, []).append(
            WikidataMatch(qid=qid, taxon_name=str(taxon).strip(), label_en=None, rank_qid=rank_qid)
        )

    return out


def _safe_strip(value: Any) -> str:
    return ("" if value is None else str(value)).strip()


def _binomial_like(value: str) -> bool:
    return bool(BINOMIAL_RE.match(value.strip()))


def get_flagged_rows(conn: sqlite3.Connection) -> list[BirdRow]:
    cur = conn.cursor()
    cur.execute("SELECT id, name_vi, name_en, name_sci FROM birds")
    rows: list[BirdRow] = []

    for (id_, vi, en, sci) in cur.fetchall():
        name_vi = _safe_strip(vi)
        name_en = _safe_strip(en)
        name_sci = _safe_strip(sci)

        if not name_en:
            continue

        # Flag if scientific name is missing, equals English name, or looks clearly non-scientific.
        if not name_sci:
            rows.append(BirdRow(id_, name_vi, name_en, name_sci))
            continue

        if name_sci.lower() == name_en.lower():
            rows.append(BirdRow(id_, name_vi, name_en, name_sci))
            continue

        # Keep rows that already look like a binomial.
        if not _binomial_like(name_sci):
            rows.append(BirdRow(id_, name_vi, name_en, name_sci))

    return rows


def wikidata_search(name_en: str, session: requests.Session) -> list[str]:
    params = {
        "action": "wbsearchentities",
        "search": name_en,
        "language": "en",
        "format": "json",
        "limit": 8,
        "uselang": "en",
        "type": "item",
    }
    resp = session.get(WIKIDATA_API, params=params, timeout=25)
    resp.raise_for_status()
    data = resp.json()
    return [item.get("id") for item in (data.get("search") or []) if item.get("id")]


def wikidata_get_taxa_batch(qids: list[str], session: requests.Session) -> dict[str, WikidataMatch | None]:
    out: dict[str, WikidataMatch | None] = {}
    if not qids:
        return out

    # Wikidata API supports multiple ids separated by '|'
    params = {
        "action": "wbgetentities",
        "ids": "|".join(qids),
        "format": "json",
        "props": "labels|claims",
        "languages": "en",
    }
    resp = session.get(WIKIDATA_API, params=params, timeout=35)
    resp.raise_for_status()
    data = resp.json()
    entities = (data.get("entities") or {})

    for qid in qids:
        ent = entities.get(qid)
        if not ent:
            out[qid] = None
            continue

        label_en = None
        labels = ent.get("labels") or {}
        if isinstance(labels, dict) and "en" in labels:
            label_en = labels["en"].get("value")

        claims = ent.get("claims") or {}

        taxon_name = None
        for claim in claims.get("P225", []) or []:
            mainsnak = claim.get("mainsnak") or {}
            datavalue = mainsnak.get("datavalue") or {}
            if datavalue.get("type") == "string":
                taxon_name = datavalue.get("value")
                break

        if not taxon_name:
            out[qid] = None
            continue

        rank_qid = None
        for claim in claims.get("P105", []) or []:
            mainsnak = claim.get("mainsnak") or {}
            datavalue = mainsnak.get("datavalue") or {}
            value = datavalue.get("value")
            if isinstance(value, dict) and value.get("id"):
                rank_qid = value.get("id")
                break

        out[qid] = WikidataMatch(qid=qid, taxon_name=str(taxon_name).strip(), label_en=label_en, rank_qid=rank_qid)

    return out


def wikidata_get_taxon(qid: str, session: requests.Session) -> WikidataMatch | None:
    params = {
        "action": "wbgetentities",
        "ids": qid,
        "format": "json",
        "props": "labels|claims",
        "languages": "en",
    }
    resp = session.get(WIKIDATA_API, params=params, timeout=25)
    resp.raise_for_status()
    data = resp.json()
    ent = (data.get("entities") or {}).get(qid)
    if not ent:
        return None

    # Extract English label
    label_en = None
    labels = ent.get("labels") or {}
    if isinstance(labels, dict) and "en" in labels:
        label_en = labels["en"].get("value")

    claims = ent.get("claims") or {}

    # P225: taxon name (scientific name)
    taxon_name = None
    for claim in claims.get("P225", []) or []:
        mainsnak = claim.get("mainsnak") or {}
        datavalue = mainsnak.get("datavalue") or {}
        if datavalue.get("type") == "string":
            taxon_name = datavalue.get("value")
            break

    if not taxon_name:
        return None

    # P105: taxon rank
    rank_qid = None
    for claim in claims.get("P105", []) or []:
        mainsnak = claim.get("mainsnak") or {}
        datavalue = mainsnak.get("datavalue") or {}
        value = datavalue.get("value")
        if isinstance(value, dict) and value.get("id"):
            rank_qid = value.get("id")
            break

    return WikidataMatch(qid=qid, taxon_name=str(taxon_name).strip(), label_en=label_en, rank_qid=rank_qid)


def choose_best_match(name_en: str, candidates: list[WikidataMatch]) -> WikidataMatch | None:
    if not candidates:
        return None

    # Prefer species rank (Q7432). If none, keep first that looks binomial.
    species = [c for c in candidates if c.rank_qid == "Q7432"]
    for c in species:
        if _binomial_like(c.taxon_name):
            return c

    for c in candidates:
        if _binomial_like(c.taxon_name):
            return c

    # Fallback: accept first with a non-empty taxon name
    return candidates[0]


def backup_db(db_path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"database_backup_{ts}.db"
    shutil.copy2(db_path, backup_path)
    return backup_path


def apply_updates(
    conn: sqlite3.Connection,
    updates: list[tuple[str, str, str, int]],
) -> None:
    # updates: (new_sci, qid, matched_label, bird_id)
    cur = conn.cursor()
    cur.executemany(
        "UPDATE birds SET name_sci = ? WHERE id = ?",
        [(new_sci, bird_id) for (new_sci, _qid, _label, bird_id) in updates],
    )


def filter_updates_for_unique_constraint(
    conn: sqlite3.Connection,
    updates: list[tuple[str, str, str, int]],
) -> tuple[list[tuple[str, str, str, int]], list[tuple[int, str, str]]]:
    """Filter out updates that would violate the UNIQUE constraint on birds.name_sci.

    Returns:
      - safe_updates: updates that can be applied without conflicts
      - skipped: list of (bird_id, new_sci, reason)
    """

    # First, handle duplicates inside the update batch itself.
    # If multiple birds want the same new_sci, keep the one with the smallest id.
    by_new: dict[str, list[tuple[str, str, str, int]]] = {}
    for u in updates:
        new_sci = u[0].strip()
        by_new.setdefault(new_sci, []).append(u)

    deduped: list[tuple[str, str, str, int]] = []
    skipped: list[tuple[int, str, str]] = []
    for new_sci, group in by_new.items():
        if len(group) == 1:
            deduped.append(group[0])
            continue
        group_sorted = sorted(group, key=lambda x: x[3])
        deduped.append(group_sorted[0])
        for (_ns, _qid, _label, bird_id) in group_sorted[1:]:
            skipped.append((bird_id, new_sci, "conflict_duplicate_target_in_batch"))

    # Second, check conflicts with existing rows in the DB.
    safe: list[tuple[str, str, str, int]] = []
    cur = conn.cursor()
    for (new_sci, qid, label, bird_id) in sorted(deduped, key=lambda x: x[3]):
        cur.execute("SELECT id FROM birds WHERE name_sci = ? AND id <> ? LIMIT 1", (new_sci, bird_id))
        row = cur.fetchone()
        if row and row[0] is not None:
            skipped.append((bird_id, new_sci, f"conflict_existing_row_id={row[0]}"))
            continue
        safe.append((new_sci, qid, label, bird_id))

    return safe, skipped


def main() -> int:
    parser = argparse.ArgumentParser(description="Fix birds.name_sci using Wikidata based on English/Vietnamese names")
    parser.add_argument("--apply", action="store_true", help="Apply updates to the database (creates a backup first)")
    parser.add_argument("--limit", type=int, default=0, help="Limit how many rows to process (0 = no limit)")
    parser.add_argument("--sleep", type=float, default=0.6, help="Sleep seconds between Wikidata API calls")
    parser.add_argument("--report", type=str, default="", help="Write CSV report to this path")
    parser.add_argument(
        "--mode",
        choices=["api-batch", "api", "sparql"],
        default="api-batch",
        help="Lookup mode: api-batch (fast, recommended), api (slow per-item), sparql (batched but may be blocked)",
    )
    parser.add_argument("--batch", type=int, default=40, help="Batch size for SPARQL or wbgetentities")
    args = parser.parse_args()

    if not DB_PATH.exists():
        print(f"[ERROR] DB not found: {DB_PATH}")
        return 2

    conn = sqlite3.connect(str(DB_PATH))
    try:
        rows = get_flagged_rows(conn)
        if args.limit and args.limit > 0:
            rows = rows[: args.limit]

        print(f"[INFO] Flagged rows to fix: {len(rows)}")
        if not rows:
            return 0

        sess = requests.Session()
        sess.headers.update({"User-Agent": USER_AGENT})

        updates: list[tuple[str, str, str, int]] = []
        unresolved: list[BirdRow] = []
        skipped_conflicts: list[tuple[int, str, str]] = []

        cache: dict[str, WikidataMatch | None] = {}
        search_cache: dict[str, list[str]] = {}

        # Mode: SPARQL (may be blocked/slow)
        if args.mode == "sparql":
            names = [r.name_en for r in rows]
            for offset in range(0, len(names), max(1, args.batch)):
                batch_names = names[offset : offset + max(1, args.batch)]
                try:
                    batch_results = sparql_batch_lookup(batch_names, sess)
                    for k, matches in batch_results.items():
                        cache[k] = choose_best_match(k, matches)
                except Exception as e:
                    print(f"[WARN] SPARQL batch lookup failed (offset={offset}): {e}")
                time.sleep(max(0.2, args.sleep))

        # Mode: api-batch (recommended)
        if args.mode == "api-batch":
            # First pass: search QIDs per bird name
            for idx, row in enumerate(rows, start=1):
                key = row.name_en.strip().lower()
                if key in search_cache:
                    continue
                try:
                    qids = wikidata_search(row.name_en, sess)
                    search_cache[key] = qids[:3]
                except Exception as e:
                    print(f"[WARN] Search failed for '{row.name_en}': {e}")
                    search_cache[key] = []
                time.sleep(args.sleep)
                if idx % 50 == 0:
                    print(f"[INFO] Search phase: {idx}/{len(rows)}")

            # Second pass: fetch entities in batches
            unique_qids: list[str] = []
            seen: set[str] = set()
            for qids in search_cache.values():
                for q in qids:
                    if q and q not in seen:
                        unique_qids.append(q)
                        seen.add(q)

            qid_to_match: dict[str, WikidataMatch | None] = {}
            for offset in range(0, len(unique_qids), max(1, args.batch)):
                batch_qids = unique_qids[offset : offset + max(1, args.batch)]
                try:
                    qid_to_match.update(wikidata_get_taxa_batch(batch_qids, sess))
                except Exception as e:
                    print(f"[WARN] Entity batch failed (offset={offset}): {e}")
                    for q in batch_qids:
                        qid_to_match[q] = None
                time.sleep(args.sleep)

            # Choose best match per English name
            for key, qids in search_cache.items():
                candidates = [qid_to_match.get(q) for q in qids]
                matches = [m for m in candidates if m]
                cache[key] = choose_best_match(key, matches)

        for idx, row in enumerate(rows, start=1):
            key = row.name_en.strip().lower()
            match = cache.get(key)

            # Mode: api (slow per-row)
            if args.mode == "api":
                try:
                    qids = wikidata_search(row.name_en, sess)
                    time.sleep(args.sleep)
                    matches: list[WikidataMatch] = []
                    for qid in qids[:3]:
                        m = wikidata_get_taxon(qid, sess)
                        time.sleep(args.sleep)
                        if m:
                            matches.append(m)
                    match = choose_best_match(row.name_en, matches)
                except Exception as e:
                    print(f"[WARN] Lookup failed for '{row.name_en}' (id={row.id}): {e}")
                    match = None

            if not match:
                print(f"[MISS] id={row.id} | en='{row.name_en}' | vi='{row.name_vi}' | old_sci='{row.name_sci}'")
                unresolved.append(row)
                continue

            new_sci = match.taxon_name.strip()
            # Skip obviously bad values
            if not new_sci or len(new_sci) > 120:
                unresolved.append(row)
                continue

            if row.name_sci.strip() == new_sci:
                print(f"[SKIP] id={row.id} | en='{row.name_en}' already sci='{new_sci}'")
                continue

            updates.append((new_sci, match.qid, match.label_en or "", row.id))
            print(
                f"[HIT]  id={row.id} | en='{row.name_en}' | old_sci='{row.name_sci}' -> new_sci='{new_sci}' | {match.qid}"
            )
            if idx % 20 == 0:
                print(f"[INFO] Processed {idx}/{len(rows)} ...")

        print(f"[INFO] Proposed updates: {len(updates)}")
        print(f"[INFO] Unresolved: {len(unresolved)}")

        if args.report:
            report_path = Path(args.report)
        else:
            report_path = Path(__file__).resolve().parent / "scientific_name_fix_report.csv"

        # Precompute old values for report output.
        row_by_id: dict[int, BirdRow] = {r.id: r for r in rows}

        with report_path.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(
                [
                    "bird_id",
                    "name_vi",
                    "name_en",
                    "old_name_sci",
                    "new_name_sci",
                    "wikidata_qid",
                    "wikidata_label_en",
                    "status",
                ]
            )
            for (new_sci, qid, label_en, bird_id) in updates:
                r = row_by_id.get(bird_id)
                old = r.name_sci if r else ""
                vi = r.name_vi if r else ""
                en = r.name_en if r else ""
                w.writerow([bird_id, vi, en, old, new_sci, qid, label_en, "PROPOSED"])
            for r in unresolved:
                w.writerow([r.id, r.name_vi, r.name_en, r.name_sci, "", "", "", "UNRESOLVED"])
            for (bird_id, new_sci, reason) in skipped_conflicts:
                r = row_by_id.get(bird_id)
                old = r.name_sci if r else ""
                vi = r.name_vi if r else ""
                en = r.name_en if r else ""
                w.writerow([bird_id, vi, en, old, new_sci, "", "", f"SKIPPED:{reason}"])

        print(f"[INFO] Report written: {report_path}")

        if not args.apply:
            print("[INFO] Dry run complete. Re-run with --apply to update the database.")
            return 0

        backup_path = backup_db(DB_PATH)
        print(f"[INFO] Backup created: {backup_path}")

        try:
            safe_updates, skipped_conflicts = filter_updates_for_unique_constraint(conn, updates)
            if skipped_conflicts:
                print(f"[WARN] Skipping {len(skipped_conflicts)} update(s) due to UNIQUE(name_sci) conflicts")
            print(f"[INFO] Applying {len(safe_updates)}/{len(updates)} safe updates")

            conn.execute("BEGIN")
            apply_updates(conn, safe_updates)
            conn.commit()
            print("[INFO] Database updated successfully")
        except Exception as e:
            conn.rollback()
            print(f"[ERROR] Failed to apply updates, rolled back: {e}")
            print(f"[INFO] Your backup remains at: {backup_path}")
            return 1

        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
