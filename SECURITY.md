# Security & Responsible Disclosure

OBRI is research software. If you discover a security issue (e.g. a dependency
vulnerability, a credential accidentally committed, or a data-handling flaw that could
expose participant data):

- **Do not** open a public issue for sensitive reports.
- Use GitHub's **private vulnerability reporting** for this repository, or contact the
  maintainers through the private channel listed on the project's GitHub organization page.
- Please include steps to reproduce and the potential impact.

**Data note.** OBRI never commits raw human datasets (fMRI, electrophysiology). If you find
any committed data file, personal identifier, credential, or private host detail, report it
privately so history can be scrubbed. See `docs/release/RELEASE_AUDIT.md` for the standing
release-audit checklist.
