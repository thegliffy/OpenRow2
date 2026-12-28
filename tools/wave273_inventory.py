#!/usr/bin/env python3
"""Wave 273: reproducible OpenRow2 live inventory reconciliation.

Reads the resident OpenRow2 MCP server, seeds/functions.csv, and the w254
recovery manifest. Writes documentation artifacts under decomp/ only.
No function names, seeds, or recovery sources are modified.
"""
import csv
import collections
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MCP_USE = "/home/gliffy/.hermes/bin/mcp-use"
LIVE_OUT = ROOT / "decomp" / "wave273_live_functions.json"
INV_OUT = ROOT / "decomp" / "wave273_inventory.csv"
SUMMARY_OUT = ROOT / "decomp" / "wave273_inventory_summary.json"
NOTES_OUT = ROOT / "tools" / "decomp_notes_wave273_inventory_reconciliation.md"
SEEDS = ROOT / "seeds" / "functions.csv"
MANIFEST = ROOT / "agent" / "w254_source_files.csv"
ADDR_SUFFIX_RE = re.compile(r"_([0-9a-f]{8})$")


def sha256_file(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def mcp_json(tool, *args):
    result = subprocess.run([MCP_USE, "openrow2", tool, *args], check=True,
                            capture_output=True, text=True)
    return json.loads(result.stdout)


def scoreboard_class(name):
    # Exact rule in mcp/server.py: startswith("FUN_") or startswith("thunk_").
    return "unnamed" if name.startswith("FUN_") or name.startswith("thunk_") else "named"


def resolve_manifest_path(value, recovered_files):
    n = os.path.normpath(value)
    candidates = []
    if "eon2-sr2/eon2/" in n:
        candidates.append("recovered/eon2/" + n.split("eon2-sr2/eon2/", 1)[1])
    if "breakpad/linux/include/breakpad/" in n:
        tail = n.split("breakpad/linux/include/breakpad/", 1)[1]
        candidates.extend([
            "recovered/eon2/tools/breakpad/linux/include/breakpad/" + tail,
            "recovered/src/" + tail,
        ])
    if n.startswith("src/"):
        candidates.append("recovered/" + n)
    if "/src/" in n:
        tail = n.rsplit("/src/", 1)[1]
        candidates.extend(["recovered/src/" + tail, "recovered/eon2/src/" + tail])
    for candidate in candidates:
        if candidate in recovered_files:
            return candidate
    return None


def main():
    live_doc = mcp_json("list_functions", "limit=10000")
    board = mcp_json("scoreboard")
    LIVE_OUT.write_text(json.dumps(live_doc, indent=2, ensure_ascii=False) + "\n")
    live_list = live_doc["functions"]
    live = {f["addr"]: f["name"] for f in live_list}
    if len(live) != len(live_list) or live_doc.get("count") != len(live_list):
        raise SystemExit("live map has duplicate addresses or a count mismatch")

    with SEEDS.open(newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        seed_rows = [(r[0], ",".join(r[1:])) for r in reader if r]
    by_entry = collections.defaultdict(list)
    for entry, name in seed_rows:
        by_entry[entry].append(name)

    recovered_files = {
        str(p.relative_to(ROOT)) for p in (ROOT / "recovered").rglob("*") if p.is_file()
    }
    tree_hash = hashlib.sha256()
    for rel in sorted(recovered_files):
        tree_hash.update((rel + "\t" + sha256_file(ROOT / rel) + "\n").encode())

    manifest_rows = list(csv.DictReader(MANIFEST.open(newline="")))
    manifest_paths = sorted({r["source_file"] for r in manifest_rows})
    path_map = {p: resolve_manifest_path(p, recovered_files) for p in manifest_paths}
    unresolved_paths = sorted(p for p, rel in path_map.items() if rel is None)
    referenced = {rel for rel in path_map.values() if rel}
    orphan_files = sorted(recovered_files - referenced)
    collisions = {
        rel: sorted(p for p, mapped in path_map.items() if mapped == rel)
        for rel in referenced
        if sum(1 for mapped in path_map.values() if mapped == rel) > 1
    }
    filecache = {}
    def recovered_text(rel):
        if rel not in filecache:
            filecache[rel] = (ROOT / rel).read_text(encoding="utf-8", errors="replace")
        return filecache[rel]
    member_missing = []
    for row in manifest_rows:
        rel = path_map[row["source_file"]]
        if rel is None or row["function"] not in recovered_text(rel):
            member_missing.append([row["function"], row["source_file"], rel])
    per_file = collections.defaultdict(list)
    for row in manifest_rows:
        per_file[row["source_file"]].append(row)
    count_mismatches = []
    for path, rows in sorted(per_file.items()):
        claims = {int(r["n_funcs_in_file"]) for r in rows}
        if len(claims) != 1 or len(rows) != claims.pop():
            count_mismatches.append([path, len(rows), sorted(claims)])

    # Recovery links: address-suffixed manifest names first, then unique live names.
    addr_link = collections.defaultdict(set)
    named_fn_files = collections.defaultdict(set)
    for row in manifest_rows:
        fn = row["function"]
        rel = path_map[row["source_file"]]
        match = ADDR_SUFFIX_RE.search(fn)
        if match:
            addr_link[match.group(1)].add(rel)
        else:
            named_fn_files[fn].add(rel)
    live_name_count = collections.Counter(live.values())
    name_link = {}
    name_ambiguous = set()
    for fn, rels in named_fn_files.items():
        entries = [addr for addr, name in live.items() if name == fn]
        for addr in entries:
            if live_name_count[fn] == 1:
                name_link[addr] = sorted(rels)
            else:
                name_ambiguous.add(addr)
    addr_not_live = sorted(addr for addr in addr_link if addr not in live)
    manifest_fn_names = {r["function"] for r in manifest_rows}
    named_fn_unmatched = sorted(
        fn for fn in manifest_fn_names
        if not ADDR_SUFFIX_RE.search(fn) and fn not in live_name_count
    )

    classes = {addr: scoreboard_class(name) for addr, name in live.items()}
    class_counts = collections.Counter(classes.values())
    first = alias = absent = 0
    absent_breakdown = collections.Counter()
    for addr, name in live.items():
        names = by_entry.get(addr, [])
        if not names:
            continue
        if names[0] == name:
            first += 1
        elif name in names:
            alias += 1
        else:
            absent += 1
            if re.match(r"^FUN_[0-9a-fA-F]+$", name):
                absent_breakdown["live_is_FUN_placeholder"] += 1
            elif name.endswith("_" + addr):
                absent_breakdown["live_is_stem_addr_placeholder"] += 1
            elif name.lower().startswith("thunk"):
                absent_breakdown["live_is_thunk"] += 1
            else:
                absent_breakdown["live_is_alternate_name_convention"] += 1

    recovery_kinds = collections.Counter()
    with INV_OUT.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["entry", "current_name", "scoreboard_class",
                         "seed_aliases", "seed_row_count", "recovery_match"])
        for addr in sorted(live):
            name = live[addr]
            aliases = [n for n in by_entry.get(addr, []) if n != name]
            if addr in addr_link:
                recovery = "addr:" + ";".join(sorted(addr_link[addr]))
                recovery_kinds["addr"] += 1
            elif addr in name_link:
                recovery = "name:" + ";".join(name_link[addr])
                recovery_kinds["name"] += 1
            elif addr in name_ambiguous:
                recovery = "name-ambiguous"
                recovery_kinds["name-ambiguous"] += 1
            else:
                recovery = ""
                recovery_kinds["none"] += 1
            writer.writerow([addr, name, classes[addr], " | ".join(aliases),
                             len(by_entry.get(addr, [])), recovery])

    ambiguous_names = sorted(
        fn for fn in named_fn_files
        if any(addr in name_ambiguous for addr, name in live.items() if name == fn)
    )
    summary = {
        "wave": "273",
        "generated_by": "tools/wave273_inventory.py",
        "inputs": {
            "live_map": {
                "path": "decomp/wave273_live_functions.json",
                "command": f"{MCP_USE} openrow2 list_functions limit=10000",
                "sha256": sha256_file(LIVE_OUT),
                "count_field": live_doc.get("count"),
                "rows": len(live_list),
                "unique_entries": len(live),
            },
            "scoreboard": {"command": f"{MCP_USE} openrow2 scoreboard", "observed": board},
            "seeds_functions_csv": {
                "path": "seeds/functions.csv", "sha256": sha256_file(SEEDS),
                "header": header, "data_rows": len(seed_rows),
                "unique_entries": len(by_entry),
            },
            "manifest_w254": {
                "path": "agent/w254_source_files.csv", "sha256": sha256_file(MANIFEST),
                "data_rows": len(manifest_rows),
                "distinct_source_files": len(manifest_paths),
                "distinct_function_names": len(manifest_fn_names),
            },
            "recovered_tree": {
                "path": "recovered", "files": len(recovered_files),
                "tree_sha256_sorted_file_hashes": tree_hash.hexdigest(),
            },
        },
        "scoreboard": {
            "rule": 'unnamed iff name starts with "FUN_" or "thunk_" (mcp/server.py)',
            "rule_named": class_counts["named"],
            "rule_unnamed": class_counts["unnamed"],
            "rule_total": len(live),
            "matches_observed": (
                class_counts["named"] == board["named"]
                and class_counts["unnamed"] == board["unnamed"]
                and len(live) == board["total"]
            ),
        },
        "seeds": {
            "data_rows": len(seed_rows), "unique_entries": len(by_entry),
            "duplicate_entry_rows": len(seed_rows) - len(by_entry),
            "alias_entries": sum(len(v) > 1 for v in by_entry.values()),
            "alias_entries_max_rows_per_entry": max(map(len, by_entry.values()), default=0),
        },
        "live_vs_seed": {
            "entries_live_only": len(set(live) - set(by_entry)),
            "entries_seed_only": len(set(by_entry) - set(live)),
            "live_equals_seed_first_row": first,
            "live_equals_seed_alias_row": alias,
            "live_name_absent_from_seed": absent,
            "live_name_absent_breakdown": dict(absent_breakdown),
        },
        "recovery_verification": {
            "manifest_paths_resolved": len(manifest_paths) - len(unresolved_paths),
            "manifest_paths_total": len(manifest_paths),
            "manifest_paths_unresolved": unresolved_paths,
            "bijection_manifest_paths_to_recovered_files": (
                not unresolved_paths and not orphan_files and not collisions
            ),
            "recovered_files_orphaned": orphan_files,
            "recovered_files_path_collisions": collisions,
            "manifest_rows_total": len(manifest_rows),
            "manifest_rows_member_found_in_recovered_file": len(manifest_rows) - len(member_missing),
            "manifest_rows_member_missing": member_missing,
            "files_where_rowcount_ne_n_funcs_in_file": count_mismatches,
            "addr_linked_entries": len(addr_link),
            "addr_linked_entries_not_in_live_map": addr_not_live,
            "name_linked_entries_unique_name": len(name_link),
            "name_ambiguous_entries": len(name_ambiguous),
            "name_ambiguous_manifest_names": ambiguous_names,
            "named_manifest_functions_with_no_live_name": len(named_fn_unmatched),
        },
        "inventory": {
            "path": "decomp/wave273_inventory.csv", "rows": len(live),
            "columns": ["entry", "current_name", "scoreboard_class",
                        "seed_aliases", "seed_row_count", "recovery_match"],
            "scoreboard_class_counts": dict(class_counts),
            "recovery_match_kinds": dict(recovery_kinds),
            "seed_aliases_nonempty_rows": sum(
                any(n != live[addr] for n in by_entry.get(addr, [])) for addr in live
            ),
        },
        "unresolved": [
            f"{absent} live names are absent from seeds; naming-wave ownership is not adjudicated here",
            "Recovery member verification is substring presence, not AST/structural confirmation",
            "No main-PE function baseline is claimed by this artifact",
        ],
    }
    SUMMARY_OUT.write_text(json.dumps(summary, indent=2, ensure_ascii=False, sort_keys=True) + "\n")
    NOTES_OUT.write_text(f"""# Wave 273 — inventory reconciliation

Status: COMPLETE for the Linux live inventory. Documentation only; no OpenRow2
names, seeds, or recovery sources were changed.

## Live scoreboard

`{MCP_USE} openrow2 scoreboard` returned
`named={board['named']}, unnamed={board['unnamed']}, total={board['total']}`.
The independent CSV classification uses the exact rule in `mcp/server.py`:
names starting `FUN_` or `thunk_` are auto-named. It reproduces
{class_counts['named']} named and {class_counts['unnamed']} auto-named rows.

## Inputs and reproducibility

Run `python3 tools/wave273_inventory.py` from the repository root. The builder
refreshes `decomp/wave273_live_functions.json` through the resident MCP server,
then writes `decomp/wave273_inventory.csv` and
`decomp/wave273_inventory_summary.json`. Input SHA-256 values and all counts
are recorded in the summary JSON.

The seed CSV contains {len(seed_rows)} data rows but only {len(by_entry)} unique
entries: {len(seed_rows) - len(by_entry)} additional alias rows. C++ names may
contain unquoted commas, so the builder uses `csv.reader` and rejoins fields
after the entry field. Aliases are preserved in `seed_aliases`; the live name
remains `current_name`.

## Recovery verification

- {len(manifest_paths)} distinct manifest source paths resolve to recovered files;
  unresolved={len(unresolved_paths)}, orphaned files={len(orphan_files)}, collisions={len(collisions)}.
- {len(manifest_rows) - len(member_missing)}/{len(manifest_rows)} manifest rows have
  their function token in the resolved recovered file.
- Per-file row counts match `n_funcs_in_file` except: {len(count_mismatches)} files.
- Live recovery links: {len(addr_link)} address-linked, {len(name_link)} unique-name-linked,
  {len(name_ambiguous)} ambiguous-name entries; {recovery_kinds['none']} entries have no verified link.

These are manifest/member checks, not proof that every game function was recovered.

## Open items

{absent} live names are absent from the seed CSV (including alternate naming
conventions and recovery placeholders). Their ownership is not adjudicated in
this documentation wave. No main-PE baseline is claimed; that remains wave 275.
""")
    print(json.dumps({
        "live_rows": len(live), "scoreboard": board,
        "inventory_rows": len(live), "seed_rows": len(seed_rows),
        "recovery_rows": len(manifest_rows),
        "recovery_member_found": len(manifest_rows) - len(member_missing),
        "recovery_paths_resolved": len(manifest_paths) - len(unresolved_paths),
        "artifacts": [str(INV_OUT), str(SUMMARY_OUT), str(NOTES_OUT)],
    }, indent=2))


if __name__ == "__main__":
    main()
