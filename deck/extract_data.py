"""Collect the numbers shown in the deck from results/ into deck/deck_data.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from report_tables import interp_queries_for  # noqa: E402
from src.model import SCENARIOS, SHORT, TARGETS, exact_targets  # noqa: E402
from src.resources import component_loader_design  # noqa: E402

RES = ROOT / "results"


def main():
    out = {}
    conv = json.load(open(RES / "convergence_adb-base.json"))
    rows = []
    for k in TARGETS:
        best = min(interp_queries_for(0.01, conv["budgets"], conv["baselines"][m][k])[0]
                   for m in ("monte_carlo", "sobol", "stratified", "importance"))
        q = interp_queries_for(0.01, conv["iqae"][k]["queries"], conv["iqae"][k]["rel_rmse"])[0]
        rows.append({"target": SHORT[k], "best_classical": best, "iqae": q})
    out["queries_1pct_base"] = rows

    sc = json.load(open(RES / "scaling.json"))
    out["bond"] = {st: [[r["n"], r["max_bond"]] for r in rs] for st, rs in sc["mps"].items()}
    # measure chain/regional at the all-pairs grid points that scaling.py skipped (n = 7, 9, 12)
    from src.mps import Portfolio, term_mps

    for st in ("chain", "regional"):
        have = {n for n, _ in out["bond"][st]}
        for n in (7, 9, 12):
            if n not in have:
                out["bond"][st].append([n, term_mps(Portfolio(n, structure=st)).max_bond])
        out["bond"][st].sort()
    out["runtime"] = {st: [[r["n"], r["seconds"]] for r in rs] for st, rs in sc["mps"].items()}
    out["exact"] = {name: exact_targets(s) for name, s in SCENARIOS.items()}
    out["loader"] = [component_loader_design(n) for n in (2, 5, 10, 20, 50)]
    json.dump(out, open(ROOT / "deck" / "deck_data.json", "w"), indent=1)
    print(json.dumps(out["queries_1pct_base"], indent=1))
    print(out["bond"])
    print([(d["n"], d["qubits"], d["cx_per_A"]) for d in out["loader"]])


if __name__ == "__main__":
    main()
