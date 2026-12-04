import io, os, random, tempfile, unittest
from contextlib import redirect_stdout
from qec_replay.analyse import drift, hot
from qec_replay.cli import main
from qec_replay.store import Recorder, summarise


def gen(path, shots, rates, seed):
    rnd = random.Random(seed)
    with open(path, "w") as fh:
        for _ in range(shots):
            fh.write("".join("1" if rnd.random() < p else "0" for p in rates) + "\n")


class T(unittest.TestCase):
    def test_summary(self):
        s = summarise(["0110", "0000", "0100"])
        self.assertEqual(s["fires"], [0, 2, 1, 0]); self.assertEqual(s["zero_syndrome_shots"], 1)

    def test_record_replay_drift(self):
        with tempfile.TemporaryDirectory() as d:
            rec = Recorder(os.path.join(d, "r"))
            base = [0.02] * 8
            for k in range(3):
                f = os.path.join(d, f"s{k}.01"); gen(f, 4000, base, k); rec.record(f, "chipA", when=f"t{k}")
            f = os.path.join(d, "new.01"); gen(f, 4000, base[:5] + [0.08] + base[6:], 99); m = rec.record(f, "chipA")
            ss = rec.sessions("chipA")
            out = drift(ss[:-1], ss[-1])
            self.assertEqual([o["detector"] for o in out], [5])
            self.assertEqual(rec.replay(m["id"])[0], open(f).readline().strip())
            self.assertEqual([h["detector"] for h in hot(m)], [5])
            with self.assertRaises(ValueError):
                rec.record(f, "chipA")

    def test_stable_no_false_alarm(self):
        with tempfile.TemporaryDirectory() as d:
            rec = Recorder(d)
            for k in range(4):
                f = os.path.join(d, f"{k}.01"); gen(f, 3000, [0.03] * 20, 100 + k); rec.record(f, "c")
            ss = rec.sessions()
            self.assertEqual(drift(ss[:-1], ss[-1]), [])

    def test_bad_input(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "bad.01"); open(f, "w").write("0101\n012\n")
            with self.assertRaises(ValueError):
                Recorder(d).record(f, "c")

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "a.01"); gen(f, 500, [0.01] * 4, 1)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["--dir", d, "record", f, "--device", "x"]), 0)
                self.assertEqual(main(["--dir", d, "drift", "--device", "x"]), 2)


if __name__ == "__main__":
    unittest.main()
