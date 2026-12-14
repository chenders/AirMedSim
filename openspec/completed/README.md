# Historical OpenSpec backfill (AirMedSim)

Generated retroactively on 2026-06-12 from git history (~422 commits on the
inspected branch lineage) and `docs/PROJECT_PLAN.md` phase markers.

## Method

- Grouped commits into **capability epochs**, not one change per commit.
- Each epoch is under `openspec/completed/<id>/` with proposal, tasks (all
  checked), and a baseline delta spec for future `openspec/specs/` merges.
- SHAs in proposals are **representative**, not exhaustive.
- Original work was **not** OpenSpec-gated; records are honest retrospectives.
- Fixups/style/CI flake commits are absorbed into the nearest epoch rather than
  given their own change folders.

## Completed epochs (chronological-ish)

| Change | Capability focus | Representative SHAs |
| --- | --- | --- |
| [foundation-sim-engine](foundation-sim-engine/proposal.md) | `simulation-engine` | dc33820, 17c1268 |
| [multi-hospital-cms-montana](multi-hospital-cms-montana/proposal.md) | `hospital-network-data` | e98d188, 4a6dfd2 |
| [web-interactive-hospital-map](web-interactive-hospital-map/proposal.md) | `web-map-visualization` | 0a569d6, 74c035b |
| [testing-cicd-foundation](testing-cicd-foundation/proposal.md) | `quality-automation` | d581f5b, 6a3554e, fa08533 |
| [simulation-playback-ui](simulation-playback-ui/proposal.md) | `simulation-playback` | e7a1c2c, 6391506, ee91a1a, ffb8326 |
| [multi-ambulance-types](multi-ambulance-types/proposal.md) | `ambulance-fleet-types` | 58d4855, 9f51d33, 97edf36 |
| [docker-compose-osrm-stack](docker-compose-osrm-stack/proposal.md) | `local-docker-stack` | 3a0be7b, aea8a8f, 9404113, 67f920f |
| [postgresql-event-persistence](postgresql-event-persistence/proposal.md) | `simulation-persistence` | 00d08d2, 4704f7d, 58be2f0, cae33ce |
| [alembic-schema-evolution](alembic-schema-evolution/proposal.md) | `database-migrations` | 8a2d854, 2f561c0, f5c149f, 2011b89 |
| [road-following-ambulance-routes](road-following-ambulance-routes/proposal.md) | `road-following-animation` | fc6d86d, 0f8689f, cb284f0, 67bb79d |
| [analysis-validation-ml-suite](analysis-validation-ml-suite/proposal.md) | `analysis-and-validation` | 5383346, b79c9dd, 23a2ffe, 7eaf91f, 2619c9c, 3beec9f |
| [production-logging-health-docker](production-logging-health-docker/proposal.md) | `service-operability` | 35534f5, 094a261, 49deff5, fc79a05, 1f137df |
| [lint-typecheck-git-hooks](lint-typecheck-git-hooks/proposal.md) | `developer-quality-gates` | edb2b0d, 3e0f17c, 75c1290, ac342e6, 7cde605, 9f98c6c |
| [weather-noaa-integration](weather-noaa-integration/proposal.md) | `weather-effects` | 235a4b2, dd7b481, 4bac304 |
| [dark-theme-default-ui](dark-theme-default-ui/proposal.md) | `web-theming` | 361b094, 840930b, d895710, 5106cae |
| [traffic-aware-routing](traffic-aware-routing/proposal.md) | `traffic-routing` | 18238a9, 8fd8a44 |
| [analytics-pdf-whatif-ui](analytics-pdf-whatif-ui/proposal.md) | `analytics-and-scenarios` | 724f8dd, 7fcc521, e567a47, 6455c7a, ce178e0, fae3f97 |
| [ambulance-lifecycle-event-contract](ambulance-lifecycle-event-contract/proposal.md) | `ambulance-lifecycle-events` | 7b4bdfc, 6300e29, a132b9f, 1bbf0c2 |
| [shareable-runs-air-filter-legend](shareable-runs-air-filter-legend/proposal.md) | `shareable-simulation-view` | b0a21d2, fd0d6f8, 01acf95, 7f6dead |
| [dual-use-ems-and-playback-ux](dual-use-ems-and-playback-ux/proposal.md) | `ems-availability-ux` | 363ee78, 1320ce8, 3d0ba58, cf62caa, d6e45d7 |
| [air-operations-altitude-phases](air-operations-altitude-phases/proposal.md) | `air-operations` | 055ea5d |
| [multi-region-configs-workforce-discharge](multi-region-configs-workforce-discharge/proposal.md) | `multi-region-scenarios` | 2741e91, 2c71b08, 00098a4, 5455d64, 69002f8, c6bb32a, 377c9df, 0bb659b |
| [modular-refactor-repository-pattern](modular-refactor-repository-pattern/proposal.md) | `code-modularity` | 3983460, 51ed195, 5e51353, 1c06193, e1e2407, be45c14 |
| [fr24-air-ambulance-tracking](fr24-air-ambulance-tracking/proposal.md) | `fr24-tracking` | fb04e9c |
| [newrelic-observability](newrelic-observability/proposal.md) | `apm-observability` | 91eb69a, 09d1c82 |

## Gated changes completed under OpenSpec (2026-12-14)

Unlike the retrospective epochs above, these were proposed, approved and
reviewed before merge.

| Change | Capability focus | PRs / merge commits |
| --- | --- | --- |
| [pii-phi-push-gate](pii-phi-push-gate/proposal.md) | `pii-phi-push-gate` | #69 `0fe9453` |
| [docker-one-command-dev](docker-one-command-dev/proposal.md) | `local-docker-stack` | #70 `fd8fe39`, #71 `6195c0b` |
| [tiered-work-gate-cross-project](tiered-work-gate-cross-project/proposal.md) | `agent-work-gate` | approved before apply; 2 deferrals tracked in `NOW.md` |

## Process bootstrap and retrospective records (2026-12-14)

These are **not** gated changes: one set up the gate itself, the other
retroactively records an investigation that happened before the gate existed.

| Change | Kind | Note |
| --- | --- | --- |
| [openspec-gate-and-tracking](openspec-gate-and-tracking/proposal.md) | process bootstrap (`skip_specs`) | optional sign-off never given; superseded by the tiered gate |
| [docker-stack-readiness-audit](docker-stack-readiness-audit/proposal.md) | retrospective investigation (`skip_specs`) | preceded the gate; led to docker-one-command-dev |

## Active (non-historical) changes

See `openspec/changes/` and the queue in `openspec/NOW.md`.

## Gaps / uncertainty

- Parallel branches and cherry-picks may duplicate tips; SHAs point at known tips.
- `feature/fr24-integration` tip may not equal `main` merge state — see that change note.
- Fine-grained UI polish (badge pixel tweaks, etc.) folded into UX epochs.
- Dependabot-only bumps generally omitted unless part of a named phase commit.
- Living specs in `openspec/specs/` are **not** fully merged yet; archive/sync
  of completed deltas into main specs is a separate future apply if desired.

## Validation

Run: `openspec validate --changes` from repo root (active changes).
Completed folders follow the same artifact shape for human/agent audit.
