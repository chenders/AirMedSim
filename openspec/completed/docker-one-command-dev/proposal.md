# Change: docker-one-command-dev

## Status: COMPLETE 2026-12-14

Merged as PR #70 (stack boot fixes, merge commit `fd8fe39`, final PASS at head
`f3bd85f`) and PR #71 (one-command stack and docs, merge commit `6195c0b`, final
PASS at head `1527a58`); independent reviews by `openai-codex/gpt-6.3-astra`
(high). Owner approved completion and archiving on 2026-12-14.

Deferred (non-blocking review P3s, follow-up candidates): partial PBF download
reuse in `setup_osrm_region.sh`; stale port 5000 in `setup_osrm.sh` completion
text; `VITE_API_URL` default for the frontend test targets; Maps-key check for
inline comments; host-mode simulations use the Docker-only OSRM host from the
scenario config (documented limitation).

Previously: APPLIED 2026-12-14.

Owner approved 2026-12-14 ("approved obviously"), reaffirmed with "i approve
both", and authorized the work ("i approve of whatever needs to be done to get
this work were talking about done").

Owner asked to get everything up to date so the whole stack runs via one Docker
command and a simple Makefile. Work was paused before apply when the owner
stopped the session and then required OpenSpec for all work.

## Why

- README still leads with host Python/Node/Poetry and calls Docker optional for
  OSRM only, which mismatches `docker-compose.yml`.
- Operators should start/stop with one obvious command (`make up` / `make down`
  or equivalent) without installing host toolchains just to run the app.
- Small compose/Make gaps block “clone → one command → UI” (env, OSRM data,
  algorithm flag, migrations, docs).

## What Changes (proposed)

1. **Makefile**
   - Keep a simple surface: e.g. `make up` / `make down` (and keep or alias
     `docker-up` / `docker-down`).
   - `up`: ensure `.env` from `.env.example` if missing; optionally warn/run
     OSRM setup when Montana data missing; `docker compose up -d --build`;
     print `http://localhost:9000`.
   - Deprecate or clearly separate hybrid host `dev` that starts Poetry
     uvicorn outside compose.
2. **Compose / OSRM**
   - Align `osrm-montana` algorithm with built data (MLD vs CH) so the
     container starts reliably with `scripts/setup_osrm.sh` output.
   - Document first-time `make setup-osrm` (or auto-invoke once).
3. **Backend boot**
   - Run DB migrations on container start (e.g. `alembic upgrade head` before
     uvicorn) so fresh postgres volumes work.
4. **Docs**
   - README Quick Start: Docker-first (Docker + `.env` + optional Maps key);
     move Python/Node/Poetry to Local development.
   - Sync `docs/DEVELOPMENT.md` / `web/README.md` pointers if they still say
     host-only quick start.
5. **Env**
   - Single root `.env` consumed by compose for `GOOGLE_MAPS_API_KEY` /
     `VITE_GOOGLE_MAPS_API_KEY`; clarify Maps key optional vs required for map
     UI.

## Non-goals

- Production hardening (`docker-compose.prod.yml` overhaul)
- Multi-region OSRM in default `up` (Montana default only unless already wired)
- Rewriting the simulation engine or frontend features
- Removing host Poetry/npm workflows for contributors who prefer them

## Capabilities

### New Capabilities

- (none)

### Modified Capabilities

- `local-docker-stack`: one-command up/down UX, OSRM algorithm alignment, migrate-on-start, Docker-first docs

## Impact

- Default path becomes Docker-only to run the web app
- Contributors still install toolchains only for local engine/test workflows

## Gates

- **G-APPROVE:** Owner approves this proposal (or a revised one)
- **G-APPLY:** Owner explicitly asks to implement/apply this change
- Until both clear, agents SHALL NOT edit compose/Makefile/README for this work

## Completion criteria (when applied)

- `make up` (or documented single command) brings stack to a reachable UI on
  :9000 after env + OSRM prerequisites
- `make down` stops the stack
- README documents Docker-first; host toolchain is not required merely to run
- Verify commands in `tasks.md` exit 0
