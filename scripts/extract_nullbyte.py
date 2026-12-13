"""Record the real Nullbyte sample run that plate II draws.

Run from a Nullbyte checkout with the package installed:
    python path/to/extract_nullbyte.py path/to/Sunless-LFL/data/nullbyte.json
It calls Nullbyte's own parsers and detectors on sample_logs/; nothing is invented.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

from nullbyte.engine import _build_detectors
from nullbyte.parsers.ingestion import collect_log_files, ingest_files

root = Path.cwd()
entries, findings = [], []
all_entries = []
for path, entry in ingest_files(collect_log_files(root / "sample_logs")):
    all_entries.append(entry)
    entries.append([path.name, entry.timestamp.isoformat(timespec="seconds")])
for detector in _build_detectors():
    for f in detector.analyze(all_entries):
        findings.append([f.rule_name, str(getattr(f.severity, "name", f.severity)),
                         f.timestamp.isoformat(timespec="seconds") if f.timestamp else None])
commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
tests = subprocess.run([sys.executable, "-m", "pytest", "-q", "--co"], capture_output=True, text=True).stdout
count = int(re.search(r"(\d+) tests? collected", tests).group(1))
out = {"source": f"https://github.com/Sunless-LFL/nullbyte/tree/{commit}", "tests": count,
       "files": sorted({e[0] for e in entries}), "entries": sorted(entries, key=lambda e: e[1]),
       "findings": sorted(findings, key=lambda f: f[2] or "")}
Path(sys.argv[1]).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
print(len(entries), "entries", len(findings), "findings", count, "tests", commit[:7])
