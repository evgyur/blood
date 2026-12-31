# Shared SDK and project isolation

A host owns one private registry, outside Git. `scripts/sdk.py` resolves an explicit
version first, then the host default; it verifies the binary's reported version.
The registry may point many permitted agents at one installed SDK. Do not download
or reconstruct the compiler, signatures or examples for each task. The six-hour
maintenance job upgrades the shared default SDK after integrity and smoke checks;
explicit project pins and existing version mappings remain unchanged. See
[maintenance](maintenance.md). Do not change existing SDK ownership/permissions.

Use the selected SDK's installed skill for its exact syntax. The upstream submodule
is a current reference snapshot, not evidence that a package/API exists in an older
SDK. Check `blood pkg search`, `blood pkg add NAME --dry-run`, `blood map --sig` and
package documentation; absence from `std.sig` alone is not absence from Blood.

For a new isolated experiment use an absolute task root with source at `ROOT/project`
and temporary/cache state outside source. Capture the SDK's absolute executable path
before changing HOME. Shell calls do not retain variables unless your tool guarantees
that contract: reestablish paths explicitly. Do not change HOME for an existing
project without a demonstrated reason. Keep the existing TMPDIR under the host's
approved scratch root; do not invent shared world-writable caches.

`package.blood` entry is a namespace plus `.main`, not a filename. Execute in the
package directory. `blood test` can miss untested main; finish with check, lint,
release build and a checked real invocation. Test exit status and expected output.
The actual compiler help owns flags; do not assume Rust syntax or build options.

## Authorized project upgrades

1. Inventory package/workspace manifests and explicit compiler paths, then bind each
   candidate to its repository owner, current branch and canonical integration ref.
   Distinguish owned projects from downloaded upstream evaluation checkouts; an
   inventory match is not permission to publish changes to a third-party project.
2. Discover the requested shared SDK with `scripts/sdk.py --version VERSION`. Read
   its installed guidance and `blood guide packages` before changing manifests.
   Use a clean worktree from the verified integration base when another writer has
   dirty files or is working on an unrelated branch. Preserve that checkout rather
   than merging over it or claiming that it was upgraded.
3. Run package operations from the directory containing `package.blood`, not the
   repository root. Read the selected compiler's help, then use
   `blood toolchain use VERSION`, `blood pkg update --dry-run` and, after review,
   `blood pkg update`. Update build-script compiler paths too. Inspect lockfile
   changes for the matching release, provenance and capabilities; do not replace
   version strings without resolving the content hashes.
4. Preview `blood rewrite --to VERSION --from OLD_VERSION`. Read its manual-migration
   notes even when it reports zero editable files. Apply only required compatibility
   changes, using actual diagnostics to identify affected functions and immediate
   callers; do not broaden capabilities or annotate every function speculatively.
5. Run native tests, check, strict structured zero-findings lint and release build,
   then execute the new binary through existing differential/consumer tests. Rebuild
   checked-in native executables; a source pin beside an old shipped binary is not
   a complete migration. Require native parity tests to detect an unexpected fallback
   to the previous implementation. Bind refreshed qualification receipts to the exact
   binary and source identity; preserve whole-service parity limits.
6. If a wider test fails on mutable external data, reproduce that exact test on the
   untouched integration base against the same source of data. Report an inherited
   failure separately; never change its threshold, hide it, or call the full suite
   green. Do not repair unrelated empirical behavior as part of a compiler upgrade.
7. Publish only the reviewed migration and source-bound receipts, then read back the
   exact integration SHA. If concurrent work prevents updating the primary checkout,
   retain the qualified artifact outside prunable scratch and name that distinction.
   After any move, recheck source/binary identity and actual execution. Derive smoke
   output from the implemented source contract or existing fixture, not an assumed
   algorithm. Treat publication, working-copy integration and service rollout as
   separate outcomes.

### Explicit TLS service migrations

For the 0.0.28 API, existing transitive `Grant` entries need `source: .Blood` as well
as their prior `via` and capability limits. Add source identity without widening the
existing grant. HTTP clients, WebSocket operations and transport layers may now need
`tls.Tls` explicitly; thread it through function `needs` and enclosing layer headers
until it reaches the composition root. A requirement on a layer belongs on the layer
header, not only its operation.

Read the installed `tls` service/backend declarations instead of guessing backend
names. `tls.Unaudited` preserves the old pure-Blood implementation only for an already
admitted synthetic fixture; it is not production TLS qualification. `tls.Disabled`
is appropriate only when the intended contract rejects TLS, not as a way to make an
existing TLS test compile. Preserve trust-root and certificate-verification behavior,
and exercise the existing trusted/untrusted TLS and transport tests after wiring.

Private host guide: optional `private_guide` in the registry. It can document paths,
access constraints and private caveats but must remain outside the repo. Store private
lessons under the configured state directory (default XDG state/blood-skill), not in
a populated distributable template. Different Unix owners need their own authorized
registry pointing to an already accessible shared SDK; this skill grants no access.
