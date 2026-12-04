from __future__ import annotations
import argparse, json, sys
from . import __version__
from .analyse import drift, hot
from .store import Recorder


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="qec-replay", description="Flight recorder for QEC detection events (Stim '01' format).")
    ap.add_argument("--dir", default=".qec-replay", help="recorder directory")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record", help="store a session of detection events")
    r.add_argument("file"); r.add_argument("--device", required=True)
    r.add_argument("--code", default=""); r.add_argument("--rounds", type=int, default=0); r.add_argument("--note", default="")
    l = sub.add_parser("list", help="list sessions"); l.add_argument("--device")
    d = sub.add_parser("drift", help="compare latest session to earlier ones")
    d.add_argument("--device", required=True); d.add_argument("--baseline", type=int, default=5)
    d.add_argument("--alpha", type=float, default=0.01)
    h = sub.add_parser("hot", help="detectors firing far above the median"); h.add_argument("session"); h.add_argument("--factor", type=float, default=3.0)
    x = sub.add_parser("replay", help="write a session back out in '01' format"); x.add_argument("session"); x.add_argument("dest")
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)
    rec = Recorder(a.dir)
    if a.cmd == "record":
        m = rec.record(a.file, a.device, a.code, a.rounds, a.note)
        print(f"recorded {m['id']}: {m['shots']} shots x {m['detectors']} detectors, mean syndrome weight {m['mean_weight']:.3f}")
        return 0
    if a.cmd == "list":
        for s in rec.sessions(a.device):
            print(f"{s['id']}  {s['time']}  {s['device']:12} {s['code']:10} shots={s['shots']:<7} weight={s['mean_weight']:.3f}  {s['note']}")
        return 0
    if a.cmd == "replay":
        rec.export(a.session, a.dest); print(f"wrote {a.dest}"); return 0
    if a.cmd == "hot":
        s = next((s for s in rec.sessions() if s["id"] == a.session), None)
        if not s:
            print("no such session"); return 2
        print(json.dumps(hot(s, a.factor), indent=2)); return 0
    ss = rec.sessions(a.device)
    if len(ss) < 2:
        print("need at least two sessions for this device"); return 2
    cur, base = ss[-1], ss[-1 - a.baseline:-1]
    out = drift(base, cur, a.alpha)
    print(f"latest {cur['id']} vs {len(base)} earlier session(s): {len(out)} detector(s) drifted")
    for o in out:
        print(f"  detector {o['detector']}: {o['baseline']} -> {o['current']} (z={o['z']})")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main())
