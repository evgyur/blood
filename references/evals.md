# Choosing ports and measuring them

Inspect the assigned portfolio and current source read-only before recommending a
rewrite. Deduplicate worktrees by verified owner/repo, pin the actual branch/SHA,
read functions/dependencies/tests, and name the exact migration boundary. A catalogue
is not an implementation request; a pure-function timing is not a production profile.

Separate numeric kernels from practical CLI/service experiments. Rank usefulness,
isolation, oracle quality, compatibility cost and measured workload. Do not accelerate
a wrapper around an already native tool or promise network/model latency gains from
a language switch. Search existing packages before proposing a handwritten parser.

Compare original, reasonably optimized original and Blood release on identical input.
Fix ordering/ties, rounding, malformed data and edge cases first. Decimal/fixed-point
must keep precision; f64 substitution is a different task. Randomized implementations
must consume the same prepared sample indices, not merely use the same seed.

Measure the kernel, parsing/serialization and complete process separately. Include
warmup, multiple runs, median, peak RSS, corpus size, parameters, versions and SHA.
A Python baseline is not a Blood speedup. Include build time, error quality and
maintenance cost; publish only what execution demonstrates, with its limits.

A requested full service port includes real API, ACL, routing, billing, durable
state and background work, not only convenient helpers. Use a contract matrix,
isolated synthetic databases, native entrypoint and effect readback. Never attach
a second writer to production state. Python facades or forwarding to the old process
are not complete native ports; count all retained processes in memory comparisons.
For SQLite/FFI follow [native compatibility](native-service-compatibility.md).

For a requested service comparison the central result is a paired old-service versus
new-service measurement, not proxy-versus-upstream latency. Report old, new and delta
for the requested metrics before compatibility detail; never substitute unmeasured
speedup. Verify mounted routes and WebSockets separately: decorator counts do not
prove the external API. Deliver real vertical slices from HTTP input through durable
effect and readback, retaining failed rows in the full contract matrix. Do not stop
at preparation when the authorized outcome continues and no concrete blocker exists.

### Paired HTTP runs with durable effects

1. Start each stack as real processes on loopback with fresh equivalent synthetic
   stores and one deterministic upstream recorder outside the measured stack.
   Alternate which stack runs first. If the origin enters a request fingerprint,
   reuse the same host, port and path sequentially within each pair after the first
   listener exits. Different ephemeral ports can legitimately change ledger hashes;
   do not strip the hash to force equality.
   Before timing, send one request of each mode through both stacks and require final
   settlement in the ledger, not just HTTP 200: a model pin that disagrees with the
   receipt policy leaves every charge held for reconciliation. Generate timestamped
   inputs such as a price catalogue once and give both stacks the same bytes;
   otherwise the catalogue hash alone makes the ledgers differ.
2. Use identical warmup and timed requests, IDs, client settings and concurrency.
   Compare responses, recorder calls and normalized persisted rows before accepting
   a timing pair. For concurrent runs, map generated admission, debit, refund and
   usage IDs to stable request identities only after checking owner, uniqueness,
   amounts and each foreign-key link. Compare rows in canonical order: completion
   order and autoincrement values may differ without a change in billing. Verify
   the exact set of request IDs at the recorder, not just its call count.
   When answers differ only at high concurrency, repeat each stack alone several
   times before changing either one: the reference itself can be nondeterministic
   after a cold start under load. Record the affected runs and the exact missing
   field in the report; never normalize that field away without counting it.
3. Record per-run latency percentiles, throughput and CPU deltas across the same
   processes. On Linux read `Rss` and `Pss` from `/proc/<pid>/smaps_rollup` and
   `VmHWM` from `/proc/<pid>/status`. Keep per-process peaks separate: summing
   non-simultaneous high-water marks does not measure a simultaneous stack peak.
   Label the route, concurrency and simulated upstream; a two-service run on one
   route is still a workload sample, not a whole-product speedup.
4. For streaming comparisons, delay the recorder's final chunk behind a controlled
   barrier. Verify that the client receives the first useful event before releasing
   the barrier, with a bounded timeout and cleanup. Measure time to first event and
   time to completion separately. A correctly formatted SSE replay of a buffered
   response proves framing only, not incremental delivery or first-event latency.

### Detect serialization before tuning the runtime

1. Hold the recorder's service time constant (e.g. 100 ms). Increment an active
   counter under a lock before the delay, update its peak, and decrement in
   `finally`. Do not sleep under the lock. Give the recorder enough threads and
   listen backlog to avoid measuring the fixture's queue. Python's
   `ThreadingHTTPServer` defaults to `request_queue_size = 5`; set a larger class
   value before binding, since changing the instance later has no effect. Then check
   the candidate's connect timeout separately: dropped SYNs are retried after about
   a second and can exceed a short limit, which looks like a provider failure.
2. Start independent persistent clients on a barrier. Run closed-loop widths
   such as 1, 4 and 8 with the same total timed requests, warmup and unique IDs.
   Rotate widths and alternate stack order across pairs. Stay below rate limits
   unless testing overload. Report measured requests separately from warmup.
3. If peak upstream concurrency stays at one while client latency rises and
   throughput plateaus, check each hop for blocking handlers before adding CPU.
   Recheck the same workloads after changing dispatch. Compare peak overlap,
   p50/p95, requests/s, CPU and memory together; more workers can trade memory
   for throughput. Keep the pre-change report bound to its original binary.
4. Prove mixed-mode overlap on the same listeners before timing it. Give each
   request a distinct marker, mix owners and models, and hold all final replies
   behind one recorder latch. For example, start four JSON and four SSE clients;
   require eight actual upstream arrivals, four distinct early content deltas,
   responsive health reads at both hops and eight in-flight reservations with no
   final charges before opening the latch. Release in `finally` with a bounded
   timeout. Then match each result, model, owner, debit and refund. If profile
   coexistence is claimed, complete a separate profile request while the latch is
   closed; this does not prove that the profile request traversed billing. A
   barrier proves overlap, not throughput: measure mixed-load timings separately.

For state writers test rollback, concurrent callers and controlled SIGKILL before
and after commit. Dispatch/finalization must preserve the timing of current-authority
checks, retry conditions and evidence required by each transition. A generic success
status is not proof of that contract; qualifying a fixed-price path does not qualify
usage-based settlement. Use authorized synthetic or anonymized corpora, never raw
private chat/logs. Deployment is separate from compatibility qualification.
