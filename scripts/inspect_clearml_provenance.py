"""Read-only provenance export for the project's ClearML dataset versions.

Reads metadata only: the dataset task, its creation dates, parents, artifact names and the file
manifest (relative path, size, hash) from the small dataset "state" record. It never calls
get_local_copy()/get_mutable_local_copy(), and never creates, modifies, finalises, uploads or
publishes anything, so no parquet data is downloaded.

Secrets are not printed: storage URLs are reduced to their scheme, and anything that looks like a
token or key is redacted from the source-code excerpts.

    python scripts/inspect_clearml_provenance.py OUT.json            # both project datasets
    python scripts/inspect_clearml_provenance.py OUT.json <dataset_id> ...

Needs the clearml package and a ClearML configuration (clearml-init; never commit ~/clearml.conf).
Unlike scripts/verify_clearml_datasets.py, which DOWNLOADS both datasets, this script only reads metadata.
"""

from __future__ import annotations

import json
import re
import sys

DATASETS = {
    "fa50f8f521e84d869134e01276c31843": "Tiny-GenImage v1.0",
    "e89e43f6109e4020aac0952af699531b": "X-AIGD-Labeled v1.0",
}
SOURCE_HINT = re.compile(
    r"hugging|hf_hub|load_dataset|snapshot_download|repo_id|revision|TheKernel01|Coxy7|"
    r"genimage|x-aigd|xaigd|parquet|add_files|add_external_files|Dataset\.create",
    re.I,
)
SECRET = re.compile(r"(hf_[A-Za-z0-9]{16,}|(?i:(token|secret|password|access_key|api_key)\s*[=:]\s*)\S+)")


def redact(text: str) -> str:
    return SECRET.sub("[REDACTED]", text)


def scheme_only(url: str | None) -> str | None:
    return url.split("://", 1)[0] + "://…" if url and "://" in url else (url and "…")


def source_lines(text: str | None, limit: int = 60) -> list[str]:
    if not text:
        return []
    return [redact(line.rstrip())[:240] for line in text.splitlines() if SOURCE_HINT.search(line)][:limit]


def inspect(dataset_id: str) -> dict:
    from clearml import Dataset

    ds = Dataset.get(dataset_id=dataset_id, silence_alias_warnings=True)  # metadata + small state record only
    task = ds._task
    data = task.data
    script = getattr(data, "script", None)
    record: dict = {
        "id": ds.id,
        "expected_name": DATASETS.get(dataset_id),
        "name": ds.name,
        "project": ds.project,
        "version": getattr(ds, "version", None),
        "tags": list(ds.tags or []),
        "status": str(getattr(data, "status", "")),
        "created": str(getattr(data, "created", "")),
        "started": str(getattr(data, "started", "")),
        "completed": str(getattr(data, "completed", "")),
        "last_update": str(getattr(data, "last_update", "")),
        "comment": redact(getattr(data, "comment", "") or ""),
        "parents": list(getattr(ds, "_dependency_graph", {}).get(ds.id, []) or []),
        "dependency_graph": {k: list(v) for k, v in (getattr(ds, "_dependency_graph", {}) or {}).items()},
        "artifacts": {
            name: {
                "size": getattr(a, "size", None),
                "type": getattr(a, "type", None),
                "url": scheme_only(getattr(a, "url", None)),
            }
            for name, a in (task.artifacts or {}).items()
        },
        "script": {
            "repository": redact(getattr(script, "repository", "") or "") if script else None,
            "branch": getattr(script, "branch", None) if script else None,
            "version_num": getattr(script, "version_num", None) if script else None,
            "entry_point": getattr(script, "entry_point", None) if script else None,
            "working_dir": getattr(script, "working_dir", None) if script else None,
            "source_hint_lines_in_diff": source_lines(getattr(script, "diff", None) if script else None),
        },
        "parameters_with_source_hints": {
            k: redact(str(v))[:240] for k, v in (task.get_parameters() or {}).items() if SOURCE_HINT.search(f"{k} {v}")
        },
    }
    files = []
    for path, entry in sorted((ds.file_entries_dict or {}).items()):
        files.append(
            {
                "path": path,
                "size": getattr(entry, "size", None),
                "hash": getattr(entry, "hash", None),
                "parent_dataset_id": getattr(entry, "parent_dataset_id", None),
            }
        )
    links = []
    for path, entry in sorted((getattr(ds, "link_entries_dict", None) or {}).items()):
        links.append(
            {
                "path": path,
                "link": redact(getattr(entry, "link", "") or ""),
                "size": getattr(entry, "size", None),
                "hash": getattr(entry, "hash", None),
            }
        )
    record["files"] = files
    record["external_links"] = links
    record["file_count"] = len(files)
    record["total_bytes"] = sum(f["size"] or 0 for f in files)
    return record


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    out, ids = sys.argv[1], sys.argv[2:] or list(DATASETS)
    results = {}
    for dataset_id in ids:
        try:
            results[dataset_id] = inspect(dataset_id)
            r = results[dataset_id]
            print(
                f"{dataset_id}: {r['name']} | project {r['project']} | created {r['created']} | "
                f"{r['file_count']} files, {r['total_bytes'] / 1e9:.3f} GB | parents {r['parents']}"
            )
        except Exception as exc:  # report and continue; never retry with write operations
            results[dataset_id] = {"error": f"{type(exc).__name__}: {redact(str(exc))[:300]}"}
            print(f"{dataset_id}: ERROR {results[dataset_id]['error']}")
    with open(out, "w") as fh:
        json.dump(results, fh, indent=1, default=str)
    print(f"wrote {out}")
    return 0 if all("error" not in r for r in results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
