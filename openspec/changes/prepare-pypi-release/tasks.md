## 1. Distribution Metadata

- [x] 1.1 Complete package metadata, explicit package discovery, optional release tooling, and source distribution manifest.
- [x] 1.2 Add a maintainer-facing release guide and pre-publication checklist.

## 2. Automation

- [x] 2.1 Add a GitHub Actions validation workflow for tests and package builds.
- [x] 2.2 Add a tag-triggered PyPI Trusted Publishing workflow that publishes validated artifacts.

## 3. Verification

- [x] 3.1 Build sdist and wheel, inspect their contents, and run package metadata checks.
- [x] 3.2 Install the wheel into an isolated environment and verify the `osp` entry point and bundled patch discovery.
