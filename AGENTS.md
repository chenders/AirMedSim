# AirMedSim agent instructions

## OpenSpec work gate (tiered; see global `~/AGENTS.md`)

Classify work as **T0–T3** before acting; when unsure, treat it as **T2**.

- **T0** read-only: answering questions, inspecting files, reporting. No change needed.
- **T1** small safe reversible fix (≤3 files, one logical hunk, no contract or
  dependency change) that the owner asked for, or that is a reversible error
  blocking owner-requested in-scope work. No OpenSpec change required. Small
  size alone never authorizes a drive-by change.
- **T2** behavior/API/schema/config/Docker-contract/process change: OpenSpec
  change under `openspec/changes/` + owner approval + owner apply ask.
- **T3** deploy, secrets, irreversible data loss, unauthorized paid spend,
  shared resources outside scope: T2 gate plus explicit authorization.

**One clear owner go-ahead is enough.** "Approved", "do it", "get this done" all
count as approval *and* apply together. Never demand a second confirmation for
the same work or re-litigate a cleared gate.

**Where things live:** standing rules here and in `~/AGENTS.md`; the ordered
queue in `openspec/NOW.md`; change history in `openspec/changes/` then
`openspec/completed/`; shipped history in git. This file must **not** grow task
lists, backlogs or changelogs — completion is recorded in OpenSpec tasks and git.

Read `openspec/README.md` for layout and `openspec/NOW.md` for what is next.

## Project notes

- Docker Compose is the supported way to run the full stack: `make up` / `make down`.
  Host Python/Node/Poetry remain for local engine work ([`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md))
  and frontend dev (`make dev-frontend`).
