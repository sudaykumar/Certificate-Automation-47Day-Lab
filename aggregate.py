"""Combine results/run_*.json into results/results_tables.md and results/results_all.json"""
import json, glob, os, statistics, platform, datetime, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "lab"))
from experiment import FAULTS
runs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(HERE, "results", "run_*.json")))]
P = ["issuance_only", "inventory", "full"]; names = {"issuance_only": "Issuance-only (primary endpoint)", "inventory": "Inventory deploy, no verification", "full": "Full design"}
def tot(p, k, f): return sum(r["log"][k][f] for r in runs if r["process"] == p)
L = ["# A3 laboratory results", "", f"Aggregated {datetime.datetime.now().isoformat(timespec='seconds')} on {platform.platform()}, Python {platform.python_version()}",
     f"5 seeds per process (11,22,33,44,55); per run: 20 certificates, 72 endpoints, 100 renewal attempts, 25% of certificates with one hidden (unregistered) dependent. Fault rates: {FAULTS}", "",
     "## Fault detection (totals over 5 runs)", "", "| Fault | Injected | " + " | ".join(names[p] for p in P) + " |", "|---|---|---|---|---|"]
lab = {"partial": "Partial deployment", "binding": "Binding gap (installed, not bound)", "hidden": "Renewals of certificates with a hidden dependent", "unverified_rollback": "Silent rollback failure"}
for k, n in lab.items():
    L.append(f"| {n} | {tot('full', k, 'injected')} | " + " | ".join(str(tot(p, k, 'detected')) for p in P) + " |")
L += ["", "## End state", "", "| Measure | " + " | ".join(names[p] for p in P) + " |", "|---|---|---|---|"]
st = {p: [r["stale_endpoints"] for r in runs if r["process"] == p] for p in P}
dep = {p: [r["dependents_total"] for r in runs if r["process"] == p] for p in P}
L.append("| Endpoints serving a superseded or wrong certificate at end (mean per run) | " + " | ".join(f"{statistics.mean(st[p]):.1f} of {statistics.mean(dep[p]):.1f}" for p in P) + " |")
L.append("| Same, as % of dependents | " + " | ".join(f"{100*sum(st[p])/sum(dep[p]):.1f}%" for p in P) + " |")
vm = [r["verify_ms_per_endpoint_median"] for r in runs if r["process"] == "full" and r["verify_ms_per_endpoint_median"]]
L.append(f"| Endpoint verification time (median of per-run medians, ms per endpoint) | n/a | n/a | {statistics.median(vm):.1f} |")
json.dump(runs, open(os.path.join(HERE, "results", "results_all.json"), "w"), indent=2)
open(os.path.join(HERE, "results", "results_tables.md"), "w").write("\n".join(L)); print("\n".join(L))
