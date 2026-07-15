## ADDED Requirements

### Requirement: Validate releases in continuous integration
The repository SHALL run the test suite and build distribution artifacts in a GitHub Actions workflow.

#### Scenario: Validate a pushed change
- **WHEN** a commit is pushed or a pull request is opened
- **THEN** CI SHALL run tests and build distribution artifacts without publishing them

### Requirement: Publish through Trusted Publishing
The repository SHALL provide a tag-triggered GitHub Actions workflow that publishes a validated distribution using PyPI Trusted Publishing.

#### Scenario: Publish a version tag
- **WHEN** a `v*` tag is pushed after the PyPI Trusted Publisher is configured
- **THEN** the workflow SHALL publish the generated artifacts without requiring a PyPI token stored in the repository
