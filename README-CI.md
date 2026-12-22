# CI

Workflow: `.github/workflows/stackforge-iso.yml`. It runs on every push to `main`, or by hand from the Actions tab.

1. `validate`: runs `preflight.py` and all tests in `testing/`.
2. `build-iso`: runs `os/base-image/build.sh`, the same script used locally, and uploads the `stackforge-mvp1-iso` artifact.

A missing ISO makes the run fail. A green run still does not prove that the ISO boots: test it in a VM.
