"""Run portable tests; opt in to archived/evidence-based tests explicitly."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"tools"))


class SyntheticT60Test(unittest.TestCase):
    def test_two_clean_synthetic_runs_are_identical(self):
        from run_demo import demo
        a,b=demo(),demo()
        self.assertEqual(a,b)
        self.assertEqual((a["turn"],a["final_city_count"],a["training_ready"]),(60,2,False))
        self.assertTrue(a["timeline"])


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--native", action="store_true", help="run the locally provisioned archival smoke suite")
    args=parser.parse_args()
    if args.native:
        needed=("runs/headless-native-rules-with-movement.json",
                "fixtures/fr2-native-expansion-religion-readback.json",
                "fixtures/jp3-shrine-boundary-readback.json")
        absent=[x for x in needed if not (ROOT/x).is_file()]
        if absent:
            parser.error("missing local, non-distributed evidence: "+", ".join(absent))
        return subprocess.call(["bash",str(ROOT/"CLOUD_SMOKE.sh")],cwd=ROOT)
    os.chdir(ROOT)
    suites=json.loads((ROOT/"data/test_suites.json").read_text(encoding="utf-8"))
    names=suites["portable_modules"]
    missing=[name for name in names if not (ROOT/"tools"/(name+".py")).is_file()]
    if missing:
        parser.error("missing published test modules: "+", ".join(missing))
    loader=unittest.defaultTestLoader
    suite=loader.loadTestsFromNames(names)
    suite.addTests(loader.loadTestsFromTestCase(SyntheticT60Test))
    print(f"Portable suite: {len(names)} modules plus T60 integration; "
          f'{len(suites["local_evidence_or_legacy_modules"])} evidence-dependent/legacy modules '
          "remain available as source and are not counted as passes.",flush=True)
    return 0 if unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful() else 1


if __name__=="__main__":
    raise SystemExit(main())
