# qec-replay

**A flight recorder for quantum error correction.**

Error-correcting quantum chips produce a stream of syndrome measurements every round. Today that data is usually decoded and thrown away. `qec-replay` keeps it: each run is stored compressed with its metadata, can be replayed exactly, and is compared against earlier runs to catch drift and failing detectors before logical error rates climb.

```bash
pip install git+https://github.com/devsoniclk/qec-replay
qec-replay record shots.01 --device chipA --code surface-d5 --rounds 25
qec-replay list --device chipA
qec-replay drift --device chipA --baseline 5      # exit 1 if any detector drifted
qec-replay hot <session-id>                       # detectors firing >3x the median
qec-replay replay <session-id> out.01             # bit-exact replay for decoders
```

Input is Stim's `01` detection-event format (one line per shot, one character per detector), so it works with `stim` sampling and hardware exports. Drift uses a per-detector two-proportion z-test with Bonferroni correction, so a stable chip does not raise false alarms.

The detector-fire-rate signal follows published work on syndrome-based drift detection; this project packages it as an everyday tool. MIT licensed, no dependencies.
