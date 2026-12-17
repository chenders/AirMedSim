# Deployment recovery

## Purpose

Protect AirMedSim persistent state across Linux releases and provide verified,
schema-aware recovery without claiming automatic reversal of database changes.

## ADDED Requirements

### Requirement: Persistent state outlives releases
The system SHALL retain database, writable cache/results and routing datasets independently of release directories. Stop, replacement and release cleanup SHALL NOT delete persistent or active dataset state.

#### Scenario: Upgrade and stop
- **GIVEN** an accepted release with simulation records and prepared routing data
- **WHEN** the operator upgrades and later stops the stack
- **THEN** records, cache/results and active routing data remain available

#### Scenario: Dataset replacement
- **GIVEN** a routing dataset is mounted by the active release
- **WHEN** a new dataset is prepared
- **THEN** preparation uses a separate versioned location and does not overwrite the mounted dataset

### Requirement: Controlled schema transition
The system SHALL complete one controlled schema transition before candidate API traffic, refuse unknown partial schemas, and require verified backup evidence before upgrading existing state. Fresh initialization SHALL be recorded distinctly from backed-up upgrades.

#### Scenario: Unknown schema
- **GIVEN** an unversioned partial application schema
- **WHEN** an apply attempts database bootstrap
- **THEN** migration and candidate startup fail with the observed schema state

#### Scenario: Existing database upgrade
- **GIVEN** an existing database and candidate schema change
- **WHEN** verified backup evidence is absent or stale
- **THEN** the upgrade is blocked before migration

#### Scenario: Fresh install
- **GIVEN** a confirmed empty deployment database
- **WHEN** first installation initializes the schema
- **THEN** the receipt records fresh initialization without claiming a prior backup

### Requirement: Atomic backup publication
The system SHALL publish a backup as valid only after successful creation and verification, recording release/schema identity and time. Partial files SHALL NOT count as backups, and local-only storage SHALL NOT be represented as off-host protection.

#### Scenario: Backup interrupted
- **GIVEN** a backup is being written
- **WHEN** creation fails or is interrupted
- **THEN** no valid completed-backup receipt is published
- **AND** previous completed backups remain intact

#### Scenario: Off-host copy unavailable
- **GIVEN** the configured off-host destination cannot be reached
- **WHEN** backup delivery runs
- **THEN** off-host protection is reported failed rather than inferred from a local dump

### Requirement: Isolated restore verification
The system SHALL restore backups only into positively identified disposable resources during verification, verify schema and representative data, and record success/failure. Verification and cleanup SHALL NOT target active database state.

#### Scenario: Restore test passes
- **GIVEN** a completed backup and distinct verified test resources
- **WHEN** restore verification runs
- **THEN** schema and representative data checks pass and timestamped evidence is recorded
- **AND** cleanup removes only owned disposable resources

#### Scenario: Isolation cannot be proved
- **GIVEN** restore target identity overlaps or is unknown relative to active storage
- **WHEN** restore verification starts
- **THEN** it refuses before database writes or cleanup regardless of isolation flags

### Requirement: Schema-aware application rollback
The system SHALL allow rollback only to a verified release compatible with the current schema. Routine rollback SHALL NOT downgrade schemas or restore database backups implicitly, and SHALL disclose interruption and post-backup data-loss boundaries.

#### Scenario: Compatible previous release
- **GIVEN** a verified previous release compatible with the current database
- **WHEN** the operator explicitly rolls back
- **THEN** the previous application is activated and acceptance checks run without database restoration

#### Scenario: Incompatible schema after failed apply
- **GIVEN** a failed candidate apply has changed the schema incompatibly with the previous application
- **WHEN** recovery is evaluated
- **THEN** automatic rollback is refused and actual schema/release state is reported
- **AND** restoration requires separate authorization

### Requirement: Recovery freshness is observable
The system SHALL schedule backups and isolated verification and report missing, failed or stale evidence against configured thresholds. Successful timer activation alone SHALL NOT count as recovery verification.

#### Scenario: Verification stale
- **GIVEN** a timer is enabled but the last successful restore check exceeds its threshold
- **WHEN** recovery status is checked
- **THEN** status reports stale verification with a nonzero result
