# AGENTS.md

lmblender is a static, Python-free host that drives Blender's Cycles path tracer (CPU, Embree, OIDN) from lmscript `_dsl_` bytecode and writes PNG/EXR/APNG. It is not a Blender fork: it builds Cycles with patches and an overlay. The combined binary is GPL-3.0-or-later; lmblender-authored files are MIT (see `SOURCE_OFFER.md`, `licenses/`).

## Relationships

```repo-map
repo: lmctl-ai/lmblender
depends_on: lmctl-ai/lmcode-cpp
```

Start at [durable-memory/index.md](durable-memory/index.md) (60-second takeover, document map, gotchas, open items, platform status).

## Quick commands

- Day-to-day work uses the released host: `lmscript examples/cornell-box.lms` from an empty directory.
- A from-source build is heavy (hours): see `BUILD.md`, `scripts/build-deps.sh`, `scripts/configure-cycles-static.sh`.
- `./test.sh` is the gate; `scripts/full-check.sh` runs the wider checks.

## Rules for agents

- Schema (`schema/lmblender.dsl.json`), `cpp/` registry and docs must stay in step; signatures must match `lmscript --lmcode-signatures`.
- New examples go in `examples/`, in `test.sh` and in the README gallery.
- Keep license files, `THIRD_PARTY_NOTICES.md` and `patches/` consistent when touching third-party code.
- Update the matching `durable-memory/` chapter when behavior or status changes.
- Do not commit secrets, build output or transcripts. Do not edit `.github/workflows` for docs work; CI is manual-dispatch.
