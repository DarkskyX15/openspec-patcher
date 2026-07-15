## 1. Project Setup

- [x] 1.1 Create the Python package, package metadata, resource loading, and user data path helpers.
- [x] 1.2 Add the declarative skill path registry and a built-in Chinese output patch.

## 2. Patch Domain

- [x] 2.1 Implement patch document parsing, SHA-256 identity, and numeric version selector validation.
- [x] 2.2 Implement user patch installation, catalog lookup, and last-used patch state.
- [x] 2.3 Implement project discovery and project `openspec.patch` manifest serialization.

## 3. Rendering and Commands

- [x] 3.1 Implement immutable-base rendering, position validation, conflict detection, and atomic file updates.
- [x] 3.2 Implement apply, status, list, and restore flows including forced restore.
- [x] 3.3 Implement the `osp` command-line interface and useful error output.

## 4. Verification

- [x] 4.1 Add fixtures and unit tests for catalog, selectors, rendering, conflicts, and restoration.
- [x] 4.2 Run the test suite and exercise representative CLI workflows.
