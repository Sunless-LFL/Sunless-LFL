# Maintenance plan · December 2026 through December 2027

[Current repository health](HEALTH.md) · [Open reviews](https://github.com/pulls?q=is%3Apr+author%3ASunless-LFL+is%3Aopen)

## One active build

Keep one feature in progress. Reserve a short daily review for an existing project. Reproduce a report, review a dependency change, improve a test, or document a limitation. Commit only when the change adds value. Leave a short issue note when investigation needs another day.

| Window | Focus | Evidence required to finish |
| --- | --- | --- |
| Dec 13–31, 2026 | Review portfolio PRs in sequence, starting with Nullbyte. Keep the monitor on hold. | Clean install, tagged test evidence, attribution review and a decision on each PR |
| Jan–Mar 2027 | Extend Nullbyte with one parser at a time | Anonymized fixture, malformed-input test, false-positive review and benchmark |
| Apr–Jun | Build a local event timeline for synthetic incident review | Correlated timestamps, redacted export, replayable demo and internship walkthrough |
| Jul–Sep | Improve one existing project at a time using feedback | Documented bug reproduction, fix, before/after measurements and a rollback path |
| Oct–Dec | Review reliability, accessibility and maintenance cost | Verify clean installs, archive superseded examples after review and publish a year-end retrospective |

## Three to four days per increment

1. Write the user problem, data boundary, acceptance test and one explicit non-goal.
2. Implement the smallest working path. Review every assisted change and explain each dependency.
3. Exercise failure cases, permissions, performance and a fresh installation.
4. Record a demo with synthetic data and review the diff. Extend the cycle if evidence is incomplete.

Weekly, check open alerts and stale reviews. Monthly, verify links and demo instructions on a clean machine, record the next maintenance item and review the pins. Never copy employer data or private coursework into a public issue.

## Dashboard operations

The calendar workflow runs daily at 04:17 UTC after merge. Its preview job is read-only. The refresh job writes only the activity SVG and health table when they change. A failed query retains the previous snapshot. Compare the snapshot date to the latest workflow run and inspect branch rules if pushes fail.

Run `python scripts/identity.py` to regenerate static assets. The calendar script uses the Actions token and the GitHub GraphQL API. Project milestones are dated evidence and should be updated only when new test results are available.
