## Purpose

TBD

## Requirements

### Requirement: Apply a selected patch
The system SHALL apply the named patch to the OpenSpec project found from the current directory, or use the last successfully applied patch ID when no ID is supplied.

#### Scenario: Apply the last patch
- **WHEN** the user runs `osp` and a last patch ID is stored in user state
- **THEN** the system SHALL apply that patch to the discovered project

### Requirement: Report project patch status
The system SHALL report the active patch references and target skill paths recorded for the discovered project.

#### Scenario: Status before first patch
- **WHEN** the user runs `osp status` in an OpenSpec project without a manifest
- **THEN** the system SHALL report that no patch is active

### Requirement: Restore active patches
The system SHALL remove either a requested active patch or all active patches and rerender the project from its manifest baseline.

#### Scenario: Restore one patch
- **WHEN** the user restores one active patch while another remains active
- **THEN** the system SHALL render the target skills using only the remaining patch references
