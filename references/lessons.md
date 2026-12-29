# Field lessons

Use upstream for syntax and these notes only for reproducible operational experience.
No claim below is a language-wide performance result.

## Search packages as well as std

Symptom: a required YAML/regex/SQLite API does not appear in `std.sig`.
Fix: inspect `blood pkg search`, package signatures and documented FFI before declaring
that support missing. Official guidance lists packages outside the standard library.
Limit: the package's presence is not proof of semantic compatibility or availability
in the selected older SDK; inspect and test the actual version.

## Test success does not exercise every entrypoint

Symptom: unit tests pass while a CLI entrypoint is invalid or behaves differently.
Fix: check, lint, release-build and invoke the binary with asserted output/exit status.
Evidence: this distinction is explicit in the official skill's finish gate.

## Portable working directories

Capture SDK path before changing HOME; separate `ROOT/project` from caches; reestablish
absolute paths across independent shell calls. Do not borrow another project's store.

## Contributions

Run `scripts/lesson.py record` after a task reveals a useful finding. This writes a
private structured note with version, symptom, reproduction, fix, evidence and limits.
After privacy review, `promote ID --reviewed-public` emits a Markdown file in
`references/lessons/`. Review, test and explicitly commit that file. Notes are not
silently inferred from private conversations and no background session scraping runs.
