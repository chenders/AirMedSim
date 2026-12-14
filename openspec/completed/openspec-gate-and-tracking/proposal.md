# Change: openspec-gate-and-tracking

## Why

The owner required that no work proceed without OpenSpec tracking: create a
spec, get approval, then be asked to implement. Prior AirMedSim agent work and
this session’s Docker discussion were not under that gate. The process itself
needed a durable rule and a project `openspec/` tree.

## What Changes

- Add mandatory OpenSpec gate to global `~/AGENTS.md` and repo `AGENTS.md`
- Initialize `openspec/` (config, README, changes layout)
- Create retroactive/proposed change records for this session’s work
- Cancel or hold any in-flight implementation todos until an approved apply ask

## Non-goals

- Implementing Docker one-command startup
- Editing application runtime code, compose behavior, or README product docs
  beyond the gate/docs needed for tracking
- Backfilling OpenSpec for the entire historical git history of AirMedSim
  (only this session’s tracked work unless the owner expands scope)

## Impact

- Agents must stop at proposal until approval + implement ask
- Existing paused Docker todos remain blocked on this gate and on
  `docker-one-command-dev` approval

## Gates

- Owner already requested this process change and retroactive specs (this change)

## Completion

- [x] Global AGENTS.md OpenSpec gate present
- [x] Repo AGENTS.md + openspec/ initialized
- [x] Session changes recorded (audit + docker-one-command-dev)
- [ ] Owner confirms gate wording is sufficient (optional sign-off) — not given;
  superseded by [tiered-work-gate-cross-project](../tiered-work-gate-cross-project/proposal.md),
  whose wording the owner approved. Archived 2026-12-14 at owner request.


## Specs

No behavior delta (`skip_specs: true`); process/tracking only.
