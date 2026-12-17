# Linux deployment

## Purpose

Provide a reproducible, explicitly activated Linux release lifecycle for AirMedSim
without changing the supported development workflow or assuming host readiness.

## ADDED Requirements

### Requirement: Identified production release
The system SHALL deploy a checksum-verified release identified by clean source commit, target architecture and exact image identities. Production application code SHALL be packaged rather than mounted from a mutable checkout.

#### Scenario: Build and promote a release
- **GIVEN** a clean identified commit and supported build platform
- **WHEN** an operator prepares and applies its release
- **THEN** packaged engine, API, static assets, configs and migrations match recorded identities
- **AND** no development reload or source bind mounts are enabled

#### Scenario: Invalid payload
- **GIVEN** a changed payload hash or incompatible architecture
- **WHEN** the operator requests apply
- **THEN** activation fails before modifying active services or database state

### Requirement: Read-only preflight
The system SHALL provide a read-only preflight reporting named prerequisite failures. Preflight SHALL NOT pull images, build, create containers, write state, migrate or restart services.

#### Scenario: Missing prerequisites
- **GIVEN** missing credentials, incompatible dataset or unavailable ingress port
- **WHEN** preflight runs
- **THEN** it returns nonzero with the specific blockers and no host mutation

### Requirement: Explicit serialized activation
The system SHALL require explicit confirmation for apply, stop and rollback, serialize mutating release operations, and record actual outcomes. Failure SHALL NOT be reported as deployment success.

#### Scenario: Concurrent apply
- **GIVEN** one release operation holds the deployment lock
- **WHEN** another apply starts
- **THEN** it refuses without changing active state

#### Scenario: Acceptance fails
- **GIVEN** activation reaches application startup
- **WHEN** readiness fails within the configured deadline
- **THEN** the operation returns nonzero and records the failed phase and recovery state
- **AND** it does not mark the candidate accepted

### Requirement: Private ingress by default
The system SHALL publish only the configured loopback ingress by default. Database, API and routing services SHALL remain unpublished. Remote access SHALL require an explicitly selected TLS and access-control boundary; TLS or CORS alone SHALL NOT be treated as authorization.

#### Scenario: Default deployment
- **GIVEN** default production network configuration
- **WHEN** the stack starts
- **THEN** no database, API or OSRM host listener is published
- **AND** ingress is bound only to loopback without claiming host ports 80 or 443

#### Scenario: Remote boundary not verified
- **GIVEN** remote ingress is requested without a verified access boundary
- **WHEN** live deployment readiness is evaluated
- **THEN** remote exposure is blocked with a named prerequisite

### Requirement: Credential separation
The system SHALL keep server credentials outside source, images, release manifests and diagnostic output, granting them only to required services. Browser Maps keys SHALL be documented as public inputs requiring application/API restrictions rather than server secrets.

#### Scenario: Inspect artifacts and diagnostics
- **GIVEN** server credentials are provisioned in restricted files
- **WHEN** an operator prepares a bundle or runs status/preflight
- **THEN** credentials do not appear in artifacts or output
- **AND** missing or unreadable required material is reported without its value

### Requirement: Real application acceptance
The system SHALL accept a release only after bounded checks prove API database readiness, valid OSRM routing and frontend/API proxy behavior. Container running state, TCP availability or a proxy-generated success alone SHALL NOT establish acceptance.

#### Scenario: OSRM unavailable while API responds
- **GIVEN** API readiness passes but OSRM routing fails
- **WHEN** release acceptance runs
- **THEN** acceptance fails despite an HTTP 200 from the generic health endpoint

#### Scenario: Custom-port ingress
- **GIVEN** an operator selects a non-standard ingress port
- **WHEN** the deployed frontend calls the API
- **THEN** it uses the configured deployed origin rather than an accidental localhost or port-9000 fallback

### Requirement: Controlled Linux boot and diagnostics
The system SHALL reconcile the accepted release at boot without building, pulling or migrating. Status and logs SHALL distinguish service lifecycle state from application health. Stop and reboot SHALL preserve persistent state.

#### Scenario: Reboot accepted release
- **GIVEN** an accepted release and persistent state
- **WHEN** the Linux host reboots
- **THEN** the same release starts with bounded readiness checks and no migration
- **AND** status separately reports lifecycle and application health

### Requirement: Explicit host verification boundary
The system SHALL distinguish repository validation from live host acceptance, report unverified host prerequisites, and require specific authorization before shared-host installation or deployment.

#### Scenario: Megadude not inspected
- **GIVEN** disposable Linux tests pass but megadude has not been inspected
- **WHEN** delivery status is reported
- **THEN** repository validation is reported as passed and megadude acceptance as unverified

### Requirement: Development compatibility
The system SHALL preserve the supported development startup and shutdown workflow while documenting a single canonical production path.

#### Scenario: Local development after deployment changes
- **GIVEN** deployment tooling is present
- **WHEN** an operator runs the existing development workflow
- **THEN** development startup and shutdown remain available without production credentials or activation
