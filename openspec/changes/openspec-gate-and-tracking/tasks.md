# Tasks — openspec-gate-and-tracking

- [x] 1. Persist OpenSpec gate in `~/AGENTS.md`
  - **Do:** Append mandatory gate section
  - **Verify:** `rg -n "OpenSpec gate" ~/AGENTS.md`
- [x] 2. Initialize AirMedSim OpenSpec tree
  - **Do:** `openspec init` (tools none), write `config.yaml`, `README.md`, `AGENTS.md`
  - **Verify:** `test -f openspec/config.yaml && test -f AGENTS.md`
- [x] 3. Retroactive session records
  - **Do:** Add `docker-stack-readiness-audit` and `docker-one-command-dev` changes
  - **Verify:** `ls openspec/changes/*/proposal.md`
- [x] 4. Hold implementation work
  - **Do:** Leave Docker apply todos paused / waiting owner prerequisite + OpenSpec approval
  - **Verify:** No unapproved mutations to compose/Makefile/README product Quick Start in this apply
