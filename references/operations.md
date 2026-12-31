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

Private host guide: optional `private_guide` in the registry. It can document paths,
access constraints and private caveats but must remain outside the repo. Store private
lessons under the configured state directory (default XDG state/blood-skill), not in
a populated distributable template. Different Unix owners need their own authorized
registry pointing to an already accessible shared SDK; this skill grants no access.
