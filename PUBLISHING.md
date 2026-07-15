# Publishing to PyPI

This repository uses GitHub OIDC Trusted Publishing. Do not add a PyPI API token to this repository, GitHub Actions secrets, or local configuration.

## Maintainer Inputs

Complete these items before the first public release:

- [ ] Confirm `openspec-patcher` is available on PyPI, or choose a new distribution name and update `pyproject.toml`.
- [x] License is MIT and its full text is present in `LICENSE`; the `license` field is set in `pyproject.toml`.
- [ ] Add the project owner as `authors` in `pyproject.toml`.
- [ ] Add canonical repository, issue tracker, and changelog URLs in `[project.urls]` in `pyproject.toml`.
- [ ] Review and bump the package `version` in `pyproject.toml` according to the intended release.
- [ ] Add release notes for that version to `CHANGELOG.md`.
- [ ] Create or claim the PyPI project under the selected owner account.

## Configure Trusted Publishing

In the PyPI project settings, add a Trusted Publisher with these values after the GitHub repository exists:

```text
Owner: <GitHub user or organization>
Repository: openspec-patcher
Workflow filename: publish.yml
Environment name: pypi
```

The environment field must match `.github/workflows/publish.yml`. Configure GitHub's `pypi` environment with required reviewers if releases need approval.

## Local Release Validation

Run this before creating a release tag:

```powershell
python -m pip install --upgrade pip
python -m pip install -e ".[publish]"
python -m unittest discover -v
Remove-Item -Recurse -Force build, dist -ErrorAction SilentlyContinue
python -m build
twine check dist/*
```

Validate the wheel in a fresh environment:

```powershell
python -m venv .release-venv
.\.release-venv\Scripts\python -m pip install dist\*.whl
.\.release-venv\Scripts\osp list
Remove-Item -Recurse -Force .release-venv
```

## Publish

After the checklist and Trusted Publisher configuration are complete:

```powershell
git tag v<version>
git push origin v<version>
```

The `publish.yml` workflow builds, validates, and publishes the artifacts. PyPI versions are immutable: correct a failed public release by incrementing the version and tagging the new release.
