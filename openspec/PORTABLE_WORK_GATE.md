# Portable work gate (copy into another repo)

Canonical policy lives in the global `~/AGENTS.md` (tiered section, applied
2026-12-14). This file is the copy-paste pack for adopting the same gate in
another repository, plus the house layout for an OpenSpec tree.

## 1. AGENTS.md blurb (paste into that repo's `AGENTS.md`)

```markdown
## OpenSpec work gate (tiered; see global `~/AGENTS.md`)

Classify work as **T0–T3** before acting; when unsure, treat it as **T2**.

- **T0** read-only: answering questions, inspecting files, reporting.
- **T1** small safe reversible fix (≤3 files, one logical hunk, no contract or
  dependency change) that the owner asked for, or that is a reversible error
  blocking owner-requested in-scope work. No change required. Small size alone
  never authorizes a drive-by change.
- **T2** behavior/API/schema/config/Docker-contract/process change: OpenSpec
  change + owner approval + owner apply ask.
- **T3** deploy, secrets, irreversible data loss, unauthorized paid spend,
  shared resources outside scope: T2 gate plus explicit authorization.

**One clear owner go-ahead is enough.** "Approved", "do it", "get this done"
count as approval *and* apply together. Never demand a second confirmation for
the same work, and never re-litigate a cleared gate.

Standing rules live here and in `~/AGENTS.md`; the ordered queue is
`openspec/NOW.md`; history is `openspec/changes/` then `openspec/completed/`;
shipped history is git. This file must not grow task lists or changelogs.
```

## 2. Layout to create

```text
openspec/
  NOW.md        # ordered queue — the only priority list
  changes/      # active work only, roughly ≤10 folders
  completed/    # shipped history warehouse (flat, stable IDs)
  specs/        # living behavior specs
  config.yaml   # openspec project config
  README.md     # points at NOW.md as the queue
```

Start with `openspec init` in the repo, then add `NOW.md` using
`openspec/NOW.md` from this repository as the template.

## 3. Adoption checklist

- [ ] `openspec init` (or confirm an existing `openspec/` tree).
- [ ] Add the AGENTS.md blurb above to the repo's `AGENTS.md`.
- [ ] Create `openspec/NOW.md` from the template; list active work in order.
- [ ] Ensure `openspec/README.md` points at `NOW.md` for "what is next".
- [ ] Move anything already finished into `completed/` so `changes/` stays small.
- [ ] Do **not** copy this repo's change backlog — priority is per-repo.

## 4. Notes

- Reordering `NOW.md` is T1 (or the owner may edit it directly). Implementing a
  newly ranked feature is T2.
- On conflict, the global `~/AGENTS.md` tiers win unless the repo states a
  stricter rule for a specific class of work.
- OpenSpec has no enforced `priority` field in the CLI at time of writing; keep
  ordering in `NOW.md` rather than in folder names or metadata.
