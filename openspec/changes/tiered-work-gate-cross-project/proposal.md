# Proposal: Tiered work gate (cross-project)

## Status

**APPLIED 2026-12-14** — owner approved 2026-12-14 ("i approve both") and
authorized the work ("i approve of whatever needs to be done to get this work
were talking about done").

This change is the full recommendation for how agents should track work without
turning `~/AGENTS.md` into a changelog or forcing every tiny task through a full
OpenSpec cycle. It is written so the same policy can roll out beyond AirMedSim.

## Why

The owner required durable tracking and explicit approval before work. A single
literal rule—“every keystroke needs a full OpenSpec change”—collides with:

- Modern OpenSpec design (`explore` may investigate without artifacts; CLI does
  not enforce human approval).
- Practical agent sessions (questions, diagnostics, one-line fixes).
- Cognitive load: stuffing task queues and changelogs into global `AGENTS.md`
  is the wrong tool (instructions ≠ backlog ≠ history).

AirMedSim already has OpenSpec; other owner repos do too. We need **one tiered
gate** that is honest, light for small work, strict for behavior change, and
portable.

## What Changes (when applied)

1. **Replace the universal-literal OpenSpec gate** in `~/AGENTS.md` with a
   **tiered gate** (T0–T3) that states when OpenSpec is required vs optional vs
   forbidden as a dumping ground.
2. **Keep OpenSpec** as the system of record for **behavior and durable process**
   changes (T2–T3), not for every chat turn.
3. **Define lightweight tracking** for small mutable work (T1): short-lived
   notes under a project-local path (or session todos), **not** global AGENTS.
4. **Publish a portable pack**: canonical policy text + optional
   `openspec/config.yaml` snippets + adoption checklist for other repos.
5. **Do not** use global or project `AGENTS.md` as a running changelog or
   done/todo board; point agents at OpenSpec `changes/` / `completed/` and
   session todos instead.
6. Optionally align pi-infra’s
   `evaluate-openspec-as-universal-work-gate` with this recommendation (archive
   or supersede after apply).

## Capabilities

### New Capabilities

- `agent-work-gate`: Normative tiers for when agents may read, propose, or
  mutate, and where tracking artifacts live.
- `lightweight-task-tracking`: Rules for small-task records that must not bloat
  AGENTS.md or full OpenSpec changes.

### Modified Capabilities

- (none in AirMedSim product specs; this is agent/process policy)

## Impact

| Area | Effect |
| --- | --- |
| `~/AGENTS.md` | Gate section rewritten to tiers (on apply) |
| `AirMedSim/AGENTS.md` | Match global tiers; drop “everything” wording |
| Other repos | Adopt via copy of canonical section + optional init |
| OpenSpec | Stays primary for T2–T3; T0–T1 stay light |
| Product code | **None** in this change |

## Non-goals

- Replacing OpenSpec with Spec Kit, BMAD, or Linear-only workflow
- Building a custom gate daemon or CI blocker in this change
- Backfilling every historical chat into OpenSpec
- Implementing `docker-one-command-dev` (separate change)
- Putting task lists or changelogs into global AGENTS.md

## Gates

- **G-APPROVE:** Owner approves this proposal (and design/specs if desired)
- **G-APPLY:** Owner explicitly asks to implement/apply the policy text updates
- Until both clear, agents SHALL NOT edit AGENTS.md under this change

## Completion (applied 2026-12-14)

- [x] Global AGENTS contains tiered gate, not universal-literal-only rule
- [x] AirMedSim AGENTS matches
- [x] Portable pack documented (`openspec/PORTABLE_WORK_GATE.md`) — later moved to [pi-infra](https://github.com/chenders/pi-infra/blob/main/docs/portable-work-gate.md)
- [x] Ordered priority queue added (`openspec/NOW.md`)
- [x] Owner can run a T1 fix without a full change folder when criteria match
- [x] T2–T3 still require OpenSpec + approval + apply ask

## Recommendation summary (for reviewers)

**Keep OpenSpec. Tier the gate. Never use AGENTS.md as a backlog/changelog.**

| Tier | Examples | Tracking | Approval before act |
| --- | --- | --- | --- |
| **T0** Read / answer | “Why does README list Poetry?”, explore code | None required (session ok) | Question is enough |
| **T1** Small safe mutate | Typo, lint one file, format, add testid, obvious bugfix in-scope | Session todo **or** one-line `openspec/changes/_scratch/` note optional; **not** full proposal | Owner said to fix **that** thing, or standing “fix reversible errors while doing X” |
| **T2** Behavior / feature / infra | Docker one-command, API change, schema, new region | Full OpenSpec change (`proposal` + specs or `skip_specs` + tasks) | Approve change **and** apply ask |
| **T3** Dangerous / shared / live | Prod deploy, secrets, data destroy, paid APIs, shared DB | OpenSpec + extra named gates in proposal | Explicit per-action words |

Default when unsure: **T2**.
