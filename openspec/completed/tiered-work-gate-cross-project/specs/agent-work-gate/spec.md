# Spec Delta — agent-work-gate

## Purpose

Normative rules for how coding agents classify work, when they may act, and
where durable tracking lives—without using AGENTS.md as a backlog or changelog.

## ADDED Requirements

### Requirement: Tier classification before mutation

Agents SHALL classify intended work as T0, T1, T2, or T3 before performing any
mutation (edit, install, migrate, deploy, or non-readonly command with side
effects). When classification is uncertain, agents SHALL treat the work as T2.

#### Scenario: uncertain scope

- **WHEN** an agent cannot tell whether a change is a small safe fix or a
  behavior/contract change

- **THEN** the agent treats it as T2 and drafts or updates an OpenSpec change
  instead of mutating under T1

### Requirement: T0 read and answer path

Agents SHALL allow T0 work—read-only investigation and answering the owner’s
question—without an OpenSpec change when the owner asked a question or
requested read-only investigation, provided the agent performs no mutations.

#### Scenario: architecture question

- **WHEN** the owner asks why a README lists host toolchains and the agent only
  reads files and reports

- **THEN** no OpenSpec change is required for that answer

### Requirement: T2 OpenSpec for behavior and durable process

Agents SHALL require an OpenSpec change, owner approval of that change, and an
owner apply/implement request before T2 work. A single clear owner go-ahead
that approves the change and expresses intent to proceed satisfies both; agents
SHALL NOT demand a second confirmation for the same work (product behavior, API,
schema, public config contracts, Docker/runtime contracts, or durable process
rules that other sessions must follow).

#### Scenario: docker one-command feature

- **WHEN** the owner wants Makefile/compose/README one-command startup
  implemented

- **THEN** agents do not implement until a T2 OpenSpec change is approved and
  the owner asks to apply it

### Requirement: T3 explicit extra authorization

Agents SHALL treat production deploys, secret handling, irreversible data loss,
paid/live external spend not already authorized, and shared-resource changes
outside stated scope as T3, requiring explicit owner authorization for that
action in addition to any OpenSpec change.

#### Scenario: paid API backfill

- **WHEN** a task would call a paid third-party API beyond a previously
  authorized budget

- **THEN** the agent stops and obtains explicit T3 authorization before calling
  it

### Requirement: AGENTS is not a task board or changelog

Agents SHALL NOT append ongoing task lists, sprint boards, or running changelogs
of completed work into global or project `AGENTS.md`. Standing rules and pointers
to OpenSpec or policy docs are allowed; done/todo inventories are not.

#### Scenario: finished feature

- **WHEN** a T2 change is completed
- **THEN** completion is recorded via OpenSpec tasks/completed/archive and git,
  not by growing a done-list section in `AGENTS.md`

### Requirement: Global tier policy is the default across projects

When this policy is applied globally, agents SHALL follow the tiered gate in
`~/AGENTS.md` for all projects unless a project AGENTS.md states a stricter
tier rule for a specific class of work.

#### Scenario: other repo small fix

- **WHEN** the owner asks for a one-line typo fix in another repo that has no
  local OpenSpec yet and the fix meets T1 criteria

- **THEN** the agent may apply the T1 path without inventing a full feature
  OpenSpec cycle, while still not using global AGENTS as the task log
