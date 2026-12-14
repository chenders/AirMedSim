# Spec Delta — lightweight-task-tracking

## Purpose

Rules for tracking small (T1) work so it stays visible without full OpenSpec
overhead or AGENTS.md pollution.

## ADDED Requirements

### Requirement: T1 eligibility

Agents SHALL use the T1 fast path only when all of the following hold: the owner
requested that fix or it is a reversible error blocking in-scope owner-requested
work; the change is small in touch set; it introduces no new public
API/schema/runtime contract or security boundary change; it is not T3; and it
can be stated in one sentence.

#### Scenario: ineligible contract tweak

- **WHEN** a “small” fix changes a public API response field
- **THEN** agents MUST NOT use T1 and SHALL require a T2 OpenSpec change

### Requirement: T1 tracking medium

For T1 work, agents SHALL track progress using session todos and/or the chat
transcript. Agents MAY create an optional OpenSpec change with `skip_specs:
true` when the owner wants a durable audit stub. Agents SHALL NOT require a full
proposal/specs/design cycle for eligible T1 work by default.

#### Scenario: lint fix while shipping

- **WHEN** the owner asked to implement an approved T2 change and a reversible
  lint error blocks the in-scope edit

- **THEN** the agent may fix that lint under T1 using normal session progress
  without a new full OpenSpec feature proposal

### Requirement: T1 still stops for missing owner intent

If no owner request covers the mutation and it is not a reversible blocker on
in-scope authorized work, agents SHALL NOT perform T1 mutations just because
they are small.

#### Scenario: drive-by refactor

- **WHEN** an agent notices a cleanup unrelated to the asked task
- **THEN** the agent leaves it unfixed or proposes a T2 change instead of
  silently editing under T1
