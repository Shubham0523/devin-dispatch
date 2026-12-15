# Cactus bug hunt (Claude Code), Cactus Compute, YC S2025

**Bug:** `_cache_root()` (`cactus/agent/fetch.py`) joins `XDG_CACHE_HOME` even when it is set but empty, so the
cache becomes the relative path `cactus/`. With `XDG_CACHE_HOME=""` (seen in containers and CI), multi-hundred-MB
engine and model downloads land in `./cactus/` of whatever directory you run from. The XDG spec says to treat an
empty value as unset.
**Fix:** `os.environ.get("XDG_CACHE_HOME") or ~/.cache` (1 line).

- Harness: **verified** (failures on the base are missing numpy/torch and no network) and **proven**:
  `tests/test_fetch.py::test_empty_xdg_cache_home_falls_back_to_the_home_cache` fails on the base, passes with the fix.
- Human review: real and new (`dupes`: nothing open), **low impact** (needs an empty env var). The agent found
  nothing more serious it could prove without the engine, GPU or network. Optional small PR.
- Cost $0.64. Self-report correct.
