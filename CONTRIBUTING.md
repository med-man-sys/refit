# Contributing

Report a reproducible problem using the issue templates. Include the Refit version,
OS, Python/browser versions, command, expected behavior and actual result. Use a
small fictional fixture where possible. Remove private URLs, paths, credentials
and business data from logs and screenshots before sharing.

For a proposed feature, describe the user problem and an example. Discuss substantial
workflow changes before implementing them. Keep fixes focused and preserve unrelated work.

Run the relevant checks from [development.md](docs/development.md). At minimum:

```bash
python3 -m unittest discover -s tests -v
python3 skills/refit/scripts/check_result.py --self-test
```

Browser changes need Playwright/Chromium checks and screenshot inspection. Gate or
installer changes need disposable-repository tests proving failure cannot install
untested work. Use only fictional data in committed fixtures. A passing visual lint
result does not establish accessibility, behavior or data correctness.

Describe the problem, resulting behavior and validation in your pull request.
Contributions are covered by the repository's MIT license. Support is best effort.
