# Design — tiered-work-gate-cross-project

## Decision drivers

1. Owner wants tracking and approval without AGENTS-as-changelog hell.
2. OpenSpec is already the house standard across repos; switching tools costs more.
3. OpenSpec CLI cannot enforce human approval; policy must live in AGENTS + habit.
4. Small tasks need a **fast path** that is still auditable when it matters.
5. Policy must be **copy-pasteable** to JobSearch, pi-infra, FR24 lanes, etc.

## D1. Keep OpenSpec; do not replace it

**Choice:** OpenSpec remains the SDD system for T2–T3.

**Rejected:** Spec Kit (heavier, greenfield-oriented), BMAD (role theater),
Task Master (queue without living specs), plain issues-only (weak agent loop).

**Why:** Brownfield change folders + living specs match the portfolio; agents
already know the layout.

## D2. Four tiers (T0–T3), not a binary gate

**Choice:** Classify work before acting; document tier in the first progress
line when doing T1+.

**Rejected:** Universal full OpenSpec for every read (unusable; fights
`explore`). Universal no-tracking (owner rejected).

## D3. Where artifacts live (anti-AGENTS-changelog)

| Kind | Location | Not here |
| --- | --- | --- |
| Standing rules | `~/AGENTS.md`, repo `AGENTS.md` | — |
| Behavior/process changes | `openspec/changes/`, then `completed/` or archive | AGENTS body |
| Small task progress | Pi todos / thread; optional project `.pi/` or `openspec/changes/` only if T2 | Global AGENTS |
| Shipped history | git log + `openspec/completed/` | AGENTS bullet farm |
| Investigation answers | Chat / optional note under an **approved** T2 explore change | Secret second wiki in AGENTS |

**Rule:** AGENTS.md may **link** to OpenSpec (“see openspec/README”) but MUST
NOT accumulate done/todo lists or release notes.

## D4. T1 fast path criteria (must all hold)

A mutation may be T1 only if **all** are true:

1. Owner asked for that fix **or** it is a reversible error blocking
   owner-requested in-scope work (existing AGENTS “fix reversible errors”).
2. Touch set is small (guideline: ≤3 files, or one logical hunk).
3. No new public API/schema/config contract, no new dependency major, no Docker
   contract change, no security/privacy boundary change.
4. No shared live system, paid API spend, or irreversible data change.
5. Easily described in one sentence; no multi-step design fork.

If any fail → **T2** (OpenSpec).

T1 **may** still create a tiny OpenSpec change with `skip_specs: true` when the
owner wants audit; it is optional, not default.

## D5. T2 OpenSpec minimum

- `proposal.md` with Why / What / Capabilities or explicit `skip_specs: true`
- `tasks.md` with checkboxes
- Delta specs when behavior changes; `skip_specs` for pure docs/tooling/process
- Stop after draft until **approval**
- Stop after approval until **apply/implement** ask
- Scope creep → update proposal + re-clear gates

## D6. T0 read path

- Owner questions and “investigate X” (read-only) are T0 by default.
- T0 may use tools to **read** and **report**.
- T0 must not edit, install, migrate, deploy, or run destructive commands.
- If investigation itself needs broad privileged access or will take multi-hour
  structured audit with deliverable file pack, promote to **T2** proposal first
  (matches pi-infra evaluate-openspec pattern).

## D7. Portable pack layout (on apply)

Canonical text lives in this change until apply, then:

1. `~/AGENTS.md` — short tier table + pointers (global)
2. Optional `~/openspec-policy/WORK-GATE.md` **or** keep only in AGENTS if owner
   prefers zero new home dirs — **owner picks on apply**
3. Per-repo: `AGENTS.md` one-liner “follows global tiered OpenSpec gate” +
   `openspec/config.yaml` context blurb
4. Adoption checklist in `tasks.md` for other repos (manual; no auto-fanout)

**Rejected:** Single mega-AGENTS that lists every project’s tasks.

## D8. Relationship to current global rule (2026-12-13)

Current global text requires OpenSpec + approval + apply even for read-only
inspection. This design **narrows** that letter while preserving the spirit
(no silent product work). Apply **replaces** the universal-literal paragraph
with the tier table; it does not stack a second conflicting gate.

## D9. AirMedSim-first, then copy

Apply order:

1. Approve this change
2. Apply policy files (global + AirMedSim)
3. Owner may later ask to apply the same AGENTS blurb to named other repos
4. `docker-one-command-dev` remains a normal T2 product change

## Alternatives considered

| Alt | Why not |
| --- | --- |
| AGENTS changelog + task list | Nightmare the owner named; unmaintainable; wrong layer |
| OpenSpec only, always full | Too heavy for T1; abandoned in practice → silent violations |
| No OpenSpec, todos only | Loses living specs and cross-session audit for real features |
| Per-tool plan mode only | Not durable across Pi/Codex/Cursor; not git-native |

## Risks

- Agents classify T2 work as T1 by mistake → mitigate with “when unsure, T2” and examples.
- Policy drift across repos → mitigate with “global wins on conflict” + short
  repo AGENTS pointer only.
- Double gate (old universal + new tiers) if apply is partial → tasks require
  deleting/replacing old paragraph in one edit.
