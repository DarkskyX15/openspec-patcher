## Purpose

TBD

## Requirements

### Requirement: Render active patches from immutable bases
The system SHALL render each target skill from its captured original content and all active patch positions, rather than incrementally modifying the current skill.

#### Scenario: Multiple non-overlapping patches coexist
- **WHEN** two active patches replace distinct original line intervals in the same skill
- **THEN** the rendered skill SHALL contain both replacements regardless of added line counts

### Requirement: Reject conflicting patch positions
The system SHALL reject a candidate patch set when two positions for the same target file overlap in original line coordinates.

#### Scenario: Overlapping positions are found
- **WHEN** one patch targets lines 12 through 15 and another targets lines 15 through 18
- **THEN** the system SHALL make no file changes and report a conflict

### Requirement: Maintain a project patch manifest
The system SHALL save original skill contents, active patch ID and SHA-256 references, and rendered skill hashes to `openspec.patch` at the project root.

#### Scenario: First patch captures a baseline
- **WHEN** a patch modifies a skill in a project without an `openspec.patch`
- **THEN** the system SHALL record that skill's full original content before writing the rendered result

### Requirement: Protect current skill modifications
The system SHALL reject ordinary apply and restore operations when a current target skill hash differs from its recorded rendered hash.

#### Scenario: Force restore after external change
- **WHEN** a target skill has changed since rendering and the user runs `osp restore -f`
- **THEN** the system SHALL rebuild the target from the recorded original content and remaining active patches
