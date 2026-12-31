"""A3 experiment: issuance-only renewal vs full lifecycle design (discovery + deploy-to-all + bind
+ endpoint verification + verified rollback). Faults are injected identically for both processes."""
import json, os, random, shutil, time, statistics
from ca import TestCA
from endpoints import Endpoint, start_all
from verify import served_fingerprint

FAULTS = {"partial": 0.10, "binding": 0.10, "deploy_fail": 0.05, "rollback_silent": 0.50}

def build_topology(rng, n_certs, n_endpoints, hidden_frac):
    """Each certificate has 1-3 registered dependents; some also have one HIDDEN (unregistered) dependent."""
    eps = list(range(n_endpoints)); rng.shuffle(eps)
    topo, it = {}, iter(eps)
    for c in range(n_certs):
        k = rng.choice([1, 1, 2, 2, 3])
        topo[c] = {"registered": [next(it) for _ in range(k)], "hidden": []}
    spare = list(it)
    for c in rng.sample(range(n_certs), int(hidden_frac * n_certs)):
        if spare: topo[c]["hidden"].append(spare.pop())
    return topo

def run(process, seed, workdir, n_certs=20, n_endpoints=72, renewals=100, hidden_frac=0.25, base_port=20000):
    rng_topo = random.Random(seed); rng_f = random.Random(seed * 7919)
    if os.path.exists(workdir): shutil.rmtree(workdir)
    ca = TestCA(os.path.join(workdir, "certs"))
    dcrt, dkey, dfp = ca.issue(["default.lab.test"])
    eps = [Endpoint(i, base_port + i, os.path.join(workdir, "state") if os.makedirs(os.path.join(workdir, "state"), exist_ok=True) is None else "", (dcrt, dkey)) for i in range(n_endpoints)]
    start_all(eps); time.sleep(0.3)
    topo = build_topology(rng_topo, n_certs, n_endpoints, hidden_frac)
    current = {}
    for c, t in topo.items():                                    # initial good state
        crt, key, fp = ca.issue([f"app{c}.lab.test"]); current[c] = fp
        for e in t["registered"] + t["hidden"]: eps[e].install(fp, crt, key); eps[e].bind(fp)

    log = {k: {"injected": 0, "detected": 0} for k in ("partial", "binding", "hidden", "unverified_rollback")}
    verify_ms = []
    for r in range(renewals):
        c = rng_f.randrange(n_certs); t = topo[c]
        f_partial = rng_f.random() < FAULTS["partial"]; f_bind = rng_f.random() < FAULTS["binding"]
        f_fail = rng_f.random() < FAULTS["deploy_fail"]; f_rbsilent = rng_f.random() < FAULTS["rollback_silent"]
        victim_pick = rng_f.random()
        crt, key, fp = ca.issue([f"app{c}.lab.test"])
        if process == "issuance_only":
            targets = t["registered"][:1]                        # renew & deploy on primary endpoint only
        elif process == "inventory":
            targets = list(t["registered"])                      # deploy to all REGISTERED dependents, no verification
        else:                                                    # full: discovery by scanning finds hidden dependents
            old = current[c]
            targets = [e for e in range(n_endpoints) if served_fingerprint(eps[e].port) == old] or t["registered"]
        all_dep = t["registered"] + t["hidden"]
        victim = targets[int(victim_pick * len(targets))]
        baseline = {e: eps[e].read() for e in targets}
        failed = False
        for e in targets:                                        # deploy
            if f_fail and e == victim:
                st = eps[e].read(); st["bound"] = "corrupt"; eps[e].write(st); failed = True; break
            if f_partial and e == victim: continue               # silently skipped
            eps[e].install(fp, crt, key)
            if f_bind and e == victim: continue                  # installed but not bound
            eps[e].bind(fp)
        if failed:
            log["unverified_rollback"]["injected"] += int(f_rbsilent)
            if not f_rbsilent:
                for e, st in baseline.items(): eps[e].write(st)
            if process == "full":
                t0 = time.perf_counter()
                bad = [e for e in targets if served_fingerprint(eps[e].port) != current[c]]
                verify_ms.append((time.perf_counter() - t0) * 1000 / len(targets))
                if bad:
                    log["unverified_rollback"]["detected"] += 1
                    for e in bad: eps[e].write(baseline[e])          # restore and re-verify
            continue                                              # renewal aborted; old cert stays
        if f_partial: log["partial"]["injected"] += 1
        if f_bind: log["binding"]["injected"] += 1
        if t["hidden"]: log["hidden"]["injected"] += 1      # counted only for renewals that were not aborted
        current[c] = fp
        if process == "full":                                     # endpoint verification on every dependent found
            t0 = time.perf_counter()
            bad = [e for e in targets if served_fingerprint(eps[e].port) != fp]
            verify_ms.append((time.perf_counter() - t0) * 1000 / len(targets))
            if bad:
                if f_partial: log["partial"]["detected"] += 1
                if f_bind: log["binding"]["detected"] += 1
                for e in bad: eps[e].install(fp, crt, key); eps[e].bind(fp)   # remediate once
        if t["hidden"] and process == "full" and all(e in targets for e in t["hidden"]):
            log["hidden"]["detected"] += 1
    # end state: endpoints serving a superseded (would-expire) or wrong certificate
    stale = 0
    for c, t in topo.items():
        for e in t["registered"] + t["hidden"]:
            if served_fingerprint(eps[e].port) != current[c]: stale += 1
    return {"process": process, "seed": seed, "log": log, "stale_endpoints": stale,
            "dependents_total": sum(len(t["registered"]) + len(t["hidden"]) for t in topo.values()),
            "verify_ms_per_endpoint_median": round(statistics.median(verify_ms), 2) if verify_ms else None}
