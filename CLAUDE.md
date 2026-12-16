# detection-as-code

Sigma rules, tested in CI against self-generated Sysmon telemetry.

## Rules
- Follow docs/rule-standards.md for naming, fields, status, levels and branch names.
- Use ATT&CK v19 tags. Never use attack.defense-evasion.
- Every rule needs a true-positive case and a benign case in tests/cases.yml.
- Add each new rule to the table in README.md.

## Checks before finishing
- pip install -r requirements.txt
- yamllint rules/ tests/cases.yml
- sigma check rules/
- python scripts/scrub_evtx.py --check $(git ls-files '*.evtx')
- python scripts/run_tests.py (install Chainsaw as shown in .github/workflows/ci.yml)
- If a check cannot run, for example because the network is blocked, say so. Never report it as passed.

## Limits
- Never invent or edit telemetry. Ian generates all EVTX samples.
- Never weaken a test, a rule or a CI check just to make it pass.
- Never add client data, real alerts, internal IPs or secrets.
- Explain detection trade-offs and let Ian decide. Never merge a PR.
