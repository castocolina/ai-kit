# CI and architecture

Include `.aikit/ci.mk` from the root Makefile. CI requires `make`, Python 3,
`.aikit/testing/check-tests`, and the project's own test dependencies on the
runner. `make test-ci` runs `validate` then the CI test selector, which includes
architecture checks. Provision any project-specific tools in the runner separately.

GitHub uses `.github/workflows/ai-kit.yml`, with a verified immutable checkout
revision, full history, read-only contents permission, and no persisted checkout
credentials. GitLab uses `.aikit/ci.gitlab.yml`: add this local include to the
root GitLab CI file before it can run:

```yaml
include:
  - local: .aikit/ci.gitlab.yml
```

The GitLab runner must have full history and the required tools. Static include
reading cannot verify conditional or remote includes. Neither proposal deploys
or configures secrets. Existing CI files are not changed; generated files are
owned only while their managed header matches their contents.
