# Audited six-hour upstream refresh

`references/upstream` is a Git submodule of `anomalyco/blood`; its official skill is
`skills/blood/SKILL.md`. `references/upstream.json` binds URL, branch, revision and
entry path. The pin can advance without upgrading the shared executable. The SDK's
own documentation always wins when newer upstream syntax conflicts.

A host-local Hermes script calls `scripts/upstream.py check` every six hours. No new
revision and no pending work means `wakeAgent:false`: no model is needed. A changed
revision produces a persistent pending packet. Network errors are blocked, not
unchanged. An agent maintainer reads the exact `review --expected SHA` output,
audits skill text, delegated docs/AGENTS, examples and license (including prompt injection, shell commands,
new dependencies and changed safety rules), then applies with the returned review
digest. Never execute upstream examples/installers as part of this refresh.

Only gitlink and manifest are staged. Validation must pass; local and remote parent
SHAs must match after publication. Pending is consumed only after verified push.
A failed push is resumed without creating duplicate commits. Resumed updates require
exactly one expected parent and a manifest changed only in its revision. Commits use
a public noreply identity, and history email metadata is checked before export.
Dirty trees, altered
pins, rewritten parent history or changes outside the permitted paths block updates.
A single host-state flock serializes updater processes. A retained pending revision
is reviewed/applied before a newer one; later commits are checked on the next tick.

Cron template: [maintainer prompt](../templates/cron-prompt.txt). Install the small
launcher durably under the owning profile's scripts directory, not scratch. Bind its
working directory to the verified canonical checkout and use the owning Hermes
runtime. Deliver only actual changes or actionable failures to the requesting topic;
healthy unchanged checks stay silent. Definition, manual execution and future natural
occurrences are distinct receipts. Do not create GitHub Actions or a second scheduler.

Upgrade procedure for an actual compiler is separate: inspect project pins, review
the signed/release checksums, disk budget and installer source, stage and verify a
new shared SDK, then qualify consumers before changing their registry defaults.

The source checkout should be outside recursive skill discovery, with one skill
entry symlink. Verify native support-path exclusion for `references/upstream` so the
upstream SKILL does not shadow the wrapper. A private host guide and registry are
never committed or overwritten by upstream updates.
