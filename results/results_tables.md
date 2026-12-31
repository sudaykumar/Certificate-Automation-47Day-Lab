# A3 laboratory results

Aggregated 2026-12-31T06:20:09 on Linux-6.8.0-149-generic-x86_64-with-glibc2.35, Python 3.10.12
5 seeds per process (11,22,33,44,55); per run: 20 certificates, 72 endpoints, 100 renewal attempts, 25% of certificates with one hidden (unregistered) dependent. Fault rates: {'partial': 0.1, 'binding': 0.1, 'deploy_fail': 0.05, 'rollback_silent': 0.5}

## Fault detection (totals over 5 runs)

| Fault | Injected | Issuance-only (primary endpoint) | Inventory deploy, no verification | Full design |
|---|---|---|---|---|
| Partial deployment | 51 | 0 | 0 | 51 |
| Binding gap (installed, not bound) | 48 | 0 | 0 | 48 |
| Renewals of certificates with a hidden dependent | 113 | 0 | 0 | 113 |
| Silent rollback failure | 15 | 0 | 0 | 15 |

## End state

| Measure | Issuance-only (primary endpoint) | Inventory deploy, no verification | Full design |
|---|---|---|---|
| Endpoints serving a superseded or wrong certificate at end (mean per run) | 24.8 of 39.8 | 11.0 of 39.8 | 0.0 of 39.8 |
| Same, as % of dependents | 62.3% | 27.6% | 0.0% |
| Endpoint verification time (median of per-run medians, ms per endpoint) | n/a | n/a | 12.6 |