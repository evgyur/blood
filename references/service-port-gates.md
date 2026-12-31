# Service-port qualification gates

For a full-service rewrite, keep the full contract matrix as the completion gate:
passing helpers or safe rejection of an unported path do not make that path
implemented. Count distinct method/path pairs separately from provider coverage:
record policy-only denials, positive dispatches and unverified provider branches
separately. A new provider behind an existing wildcard is not a new HTTP route.
For each wildcard, derive the expected method × provider × operation matrix from
both the mounted router and the handlers it delegates to. Test each operation's
own permission and normalized payload; one successful provider call cannot
qualify sibling operations. Derive authorization coverage from mounted dependencies
and manual checks. Verify customer-wide restrictions on sibling keys before provider
availability checks; test scoped metadata visibility separately from dispatch rights.
Take the expected result of every edge case from the running reference, including
cases the candidate refuses. A test that asserts the candidate's own 400 turns a
missing feature into a passing guard. Feed both sides replayed agent history (empty
and multipart content, reasoning items, legacy or oversized tool IDs, malformed names)
and keep a separate short list of deliberate, documented stricter refusals.
On each continuation, select an unmet parent criterion and identify the exact
observation that would close it. If a counter stays flat, distinguish a new
implementation from added test coverage and name the remaining counterexample.
When the last difference is a transport or resource boundary, exercise it through
both real listeners; keep the row open rather than relaxing the limit or editing
the acceptance flag to count a narrower fixture. Run the strict acceptance command
without inventory flags before declaring parity.
Report passing suites, implemented routes and fully verified contracts separately:
an inventory can exit successfully while every contract still lacks proof.
Verify a paid proxy against both the upstream recorder and the durable ledger,
including binary bodies, interrupted reads and replay. For every route, send a body
just below and just above the reference's size limit through the real listener:
small fixtures hide a lower framework default (see [field lessons](lessons.md)).
Separate TLS negotiation,
HTTP dispatch, complete response framing and durable settlement in the evidence.
Keep the recorder running across a candidate restart: a same-process replay alone
cannot distinguish a durable guard from an in-memory cache. Trace each public entrypoint
to the settlement code it actually invokes; an unused pricing helper is not the
billing contract. Verify every alias against the same recorder and ledger. For protocol adapters, validate the original evidence before conversion. Bind
creation, deltas and completion to the same response and selected model. Reject
conflicting event names, terminal events and usage counters before settlement;
generated stream markers, defaulted counters and local upgrades are not proof.
Keep customer/key scope in upstream session and cache identities, not just ledger
IDs. Test two owners reusing the same client session on the same profile.
For paid asynchronous jobs, qualify status refresh and capacity admission together.
A poll is evidence, not a slot grant: recheck ownership and capacity transactionally
before admitting another job. Persist verified terminal evidence, including definitive
refusals, before accounting. Qualify recovery through the real expiry sweep and
same-operation retry: settle or refund exactly once without redispatch, and retain
unknown outcomes for reconciliation. For buffered paid results, commit settlement
before delivery. For incremental streams, allow validated nonterminal deltas, but
withhold terminal success and `[DONE]` until verified usage commits. Test the live
stream path separately from buffered SSE framing and ordinary JSON workers.
Lead a requested speed/memory comparison with paired incumbent/candidate measurements
on equivalent whole-service workloads; partial-process RSS is not that result.
Qualify sequential and concurrent service behavior separately. Verify actual
upstream overlap; a fast single request can hide a serialized network path.
For money-bearing ports, qualify numeric transport from persisted storage through
serialization and parsing into the decision, not just the arithmetic helper.
Follow [native service qualification](native-service-compatibility.md)
for decimal boundaries, migrations, alias replay, SSE and WebSocket accounting,
and interrupted batch recovery.

Run the long regression as a tracked background job and wait for its completion
notice or exact PID. A `pgrep -f runner.py` loop matches its own shell command and
never ends. Do not edit project, tools or the reference manifest while it runs: the
source-bound receipt becomes stale. Run the suites touched by a change first, then
the full regression once. Fetch the remote branch immediately before that full run and
again before committing: a parallel change, such as an SDK migration, invalidates the
receipt and costs a second full run. If the branch moved, merge it, rebuild with the
merged SDK pin and rerun the full regression. Resolve generated evidence conflicts by
regenerating the files, never by hand-merging receipts from two different binaries.
Commit and push each fully green milestone before starting the next slice, so an
interruption cannot mix qualified and uncompiled code.

While developing a large differential suite, temporarily collect every mismatch in one
run instead of stopping at the first: each build-and-run cycle is slow, and one cause
often explains several rows. Restore fail-fast assertions before qualification, so a
printed difference cannot pass as success.

Bind regression, resume and benchmark receipts to the binary, source and test
helpers, dependency lock and frozen reference manifest. Reject stale evidence
when any of those inputs changes, even when the binary hash stays the same.
When resuming an interrupted qualification, reconcile the existing binary,
per-suite receipts and remaining processes before rebuilding or rerunning. Preserve
verified successes on identical inputs, keep operator-confirmed results distinct
from machine receipts, and execute only the unresolved remainder. For a changed
Blood service build, run the full isolated regression again without asking for
fresh permission to repeat previously passed suites. Never count an earlier
binary's passes toward the new build. A build callback closes the build step,
not the full-service goal. When an interruption removes a feature, revise the
parent matrix and negative controls, not the deployment permissions. An isolated
port stays isolated: changing live grants, release selectors, service processes
or routing requires explicit scope for that effect. Report the first unmet parent
criterion alongside the subtask result. Do not mark an unrecorded active suite successful or
silently retry its unknown effects. Use the interrupted-qualification recipe in
the native service reference; runner hardening must not replace the remaining port.
