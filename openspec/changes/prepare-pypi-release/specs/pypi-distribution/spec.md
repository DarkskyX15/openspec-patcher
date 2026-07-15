## ADDED Requirements

### Requirement: Build complete Python distributions
The project SHALL build both a source distribution and wheel that include package metadata, command-line entry points, the skill path registry, and bundled patch documents.

#### Scenario: Install the built wheel
- **WHEN** a user installs the built wheel into an isolated environment
- **THEN** the `osp` command SHALL be available and `osp list` SHALL discover the bundled `zh-cn-output` patch

### Requirement: Provide reproducible release validation
The project SHALL document and expose optional tooling to build distributions and validate their metadata before upload.

#### Scenario: Validate release artifacts
- **WHEN** a maintainer follows the release validation command sequence
- **THEN** it SHALL run tests, build both artifact types, and run `twine check` on every artifact
