"""Recorder storage: one directory, an index.jsonl and one compressed file per session.

Input is Stim's '01' detection-event text format: one line per shot, one 0/1
character per detector. Sessions are summarised on record so reports stay fast."""
from __future__ import annotations
import gzip, hashlib, json, os, shutil
from datetime import datetime, timezone
from typing import Dict, List, Optional


def read_01(path: str) -> List[str]:
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt") as fh:
        shots = [l.strip() for l in fh if l.strip()]
    if not shots:
        raise ValueError("no shots in file")
    n = len(shots[0])
    for i, s in enumerate(shots):
        if len(s) != n or set(s) - {"0", "1"}:
            raise ValueError(f"line {i + 1}: expected {n} characters of 0/1")
    return shots


def summarise(shots: List[str]) -> Dict:
    n = len(shots[0])
    fires = [0] * n
    weights = []
    for s in shots:
        w = 0
        for i, ch in enumerate(s):
            if ch == "1":
                fires[i] += 1; w += 1
        weights.append(w)
    return {"shots": len(shots), "detectors": n, "fires": fires,
            "mean_weight": sum(weights) / len(shots), "zero_syndrome_shots": sum(w == 0 for w in weights)}


class Recorder:
    def __init__(self, root: str):
        self.root = root
        os.makedirs(os.path.join(root, "sessions"), exist_ok=True)
        self.index = os.path.join(root, "index.jsonl")

    def sessions(self, device: Optional[str] = None) -> List[Dict]:
        if not os.path.exists(self.index):
            return []
        out = [json.loads(l) for l in open(self.index) if l.strip()]
        return [s for s in out if device is None or s.get("device") == device]

    def record(self, path: str, device: str, code: str = "", rounds: int = 0, note: str = "", when: str = "") -> Dict:
        shots = read_01(path)
        raw = "\n".join(shots).encode()
        sid = hashlib.sha256(raw).hexdigest()[:16]
        if any(s["id"] == sid for s in self.sessions()):
            raise ValueError(f"session {sid} already recorded")
        with gzip.open(os.path.join(self.root, "sessions", sid + ".01.gz"), "wb") as fh:
            fh.write(raw + b"\n")
        meta = {"id": sid, "time": when or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "device": device, "code": code, "rounds": rounds, "note": note, **summarise(shots)}
        with open(self.index, "a") as fh:
            fh.write(json.dumps(meta) + "\n")
        return meta

    def replay(self, sid: str) -> List[str]:
        return read_01(os.path.join(self.root, "sessions", sid + ".01.gz"))

    def export(self, sid: str, dest: str) -> None:
        with gzip.open(os.path.join(self.root, "sessions", sid + ".01.gz"), "rb") as src, open(dest, "wb") as out:
            shutil.copyfileobj(src, out)
