# Native survey worker

The ordinary `worker` still uses the explicitly configured Rust backend. Enable the native worker only when you intend to permit Modrinth downloads and writes. On Linux:

```sh
mkdir -m 700 reports native-jar-cache
HOPPER_BLOOD_NATIVE_WORKER=online \
HOPPER_BLOOD_WORKER_REPORT_DIR="$PWD/reports" \
hopper worker "$PWD/native-jar-cache" /path/to/hopper/library < jobs.ndjson
```

Each job is the existing upstream JSON object (`slug`, Modrinth `project`, optional `versions`, `all`, `report`); place `report` directly inside the configured private directory. Each response is one flushed line: `{"needs":"newest"}`, `{"needs":"all"}`, `{"done":"…"}`, or `{"error":"…"}`. Completed jobs atomically save compact Horizon report JSON, exactly like Rust for the tested cases. A matching filename alone is not a cache hit. Closed licenses stop before opening the cache, selecting a version, or downloading. A failed job does not poison the next one.

* The dedicated cache stores only complete, authenticated, publicly licensed files. Rust's unrelated slim-JAR cache is not trusted. Damaged entries are redownloaded; extra guards refuse ambiguous hashes and conflicting embedded licenses.
* Each line runs in a child process. The supervisor exits **124** when a job exceeds **300 seconds**. Idle time between input lines is unlimited. This is a stronger, fixed deadline than Rust's 300–600-second watchdog. It trades repeated process startup and, for a ready job, mapping-library load for fault isolation.
* Native intentionally confines writes to regular portable `.json` names directly inside the user-selected private directory. Symlink or external destinations are rejected, and exceeding the 16 MiB input-line limit is an error. A malformed job terminates the worker with status 1; its JSON parser's explanation can differ from Rust. No native job silently falls back to Rust.

Reproduce with `python3 cli/proof/frontdoor.py --worker-only --out worker-results.json` from the Blood workspace. The proof uses private loopback responses; it tests interactive line flushing, actual complete report bytes, real cache hits, and real timeout termination using a scaled test-only budget. It does not run a Minecraft client.
