# Awrlod — Risk Register

**Version:** 0.1  
**Status:** Active; review at every milestone

| ID | Risk | Probability | Impact | Mitigation |
|---|---|---|---|---|
| R-01 | Platform terms prohibit intended extraction | High | Critical | Verify permitted integrations before enabling adapters |
| R-02 | Platform changes integration behavior | High | High | Isolate adapters and monitor compatibility |
| R-03 | Media processing cost grows unexpectedly | High | High | Apply duration, size, CPU, and concurrency limits |
| R-04 | SSRF vulnerability | Medium | Critical | Strict URL, DNS, redirect, and IP validation |
| R-05 | Malicious media exploits processing tools | Medium | Critical | Isolated workers, least privilege, patched dependencies |
| R-06 | Temporary files survive expiry | Medium | High | Storage lifecycle policies and cleanup monitoring |
| R-07 | Shared networks create unfair quotas | Medium | Medium | Temporary browser token plus aggregate network limits |
| R-08 | Hosting cannot run workers or FFmpeg | High | High | Verify infrastructure before committing to provider |
| R-09 | Traffic exceeds capacity | Medium | High | Queue limits, backpressure, and scaling |
| R-10 | Copyright complaints | Medium | High | Permission policy, reporting, and takedown process |
| R-11 | Download token leaks | Medium | High | Short-lived signed tokens and access validation |
| R-12 | Integration costs exceed budget | Medium | High | Cost model and per-job resource limits |

## Release blockers

- R-01: no adapter is enabled without a verified permitted access path.
- R-08: production deployment requires verified worker and media-processing support.