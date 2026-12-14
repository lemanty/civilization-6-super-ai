# Offline simulator development package

Start with [HANDOFF.md](../HANDOFF.md). Use Python 3.12; no third-party
packages, game install, or network access are required for the public tests.

```bash
python3 -B offline_simulator/run_demo.py --trace /tmp/civ6-demo-trace.json
python3 -B offline_simulator/run_tests.py
```

The demo map and rule catalog are project-authored synthetic fixtures, not
official game content. The demo runs two cities to T60 without training or
claiming original-engine fidelity. The suite lists native-evidence/legacy modules
separately, without counting them as passing. Supply approved native fixtures
locally for `python3 offline_simulator/run_tests.py --native`; it reads files
only and never launches Civ. To export rules on a machine that has the
authorized local game database, use
`python3 offline_simulator/tools/headless_rules_catalog.py --database LOCAL_DB --output LOCAL_JSON`.
Keep the resulting catalog and all native inputs under ignored local paths.
Some older tests need additional local archives. Standalone native collectors
are optional and are never run by default.
