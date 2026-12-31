# Field lessons

Use upstream for syntax and these notes only for reproducible operational experience.
No claim below is a language-wide performance result.

## Recorded field notes

- [Trusted discovery roots for shared skill sources](lessons/b31bebbf0f4643a0bf23cc3aecaafe3a.md).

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

## Exercise every JSON writer branch

For `std.json.Writer` in Blood 0.0.26, pair each `begin_object()` / `begin_array()`
with its matching close on every successful branch before `finish()`. Closing the
last nested object does not close the root. A missing close can pass check, lint
and release build but trap at `finish()` when the branch first serves a request.
Run the built handler with omitted, empty and populated optional subobjects;
parse the recorder's payload, check defaults and issue a second request to the
same process. A denied fixture may never reach the writer.

`Writer.raw` and `field_raw` can raise `std.json.Bad`, unlike the typed `field`
methods. Map it to the operation's own refusal when embedding a prepared fragment.

## Check range arguments and visible fallbacks

In Blood 0.0.26, `Bytes.push_str_range(text, start, len)` takes a length, not an end
offset. Both compile, and calls starting at zero behave identically, so test a
nonzero start. Do not turn a failed `to_str()` into `""`: an empty identifier or
answer looks like valid data and hides the wrong range. Propagate the error or
keep the original text.

## Raise the listener body limit, not only the route limit

Symptom: with Blood 0.0.26 HTTP defaults, bodies above 1 MiB are refused although the
route declares a larger `.Worker { max_bytes }`. The listener's `http.Config.max_body`
applies first, so long agent histories and image edits fail while small tests pass.
Fix: pass `http.ServeOptions { config:http.Config { max_body:LIMIT } }` to
`http.serve_exchange` or `http.serve_with` in every serving mode, sized for the largest
route. Then enforce each smaller route's own limit in its handler, after the same
authorization step as the reference, to return the reference's status and body.
Limit: anything above the listener or `.Worker` cap still gets the framework's
plain-text 413 before the handler runs. Record that difference. Recheck the default
with `blood show http.Config http.ServeOptions` in the selected SDK.

## Portable working directories

Capture SDK path before changing HOME; separate `ROOT/project` from caches; reestablish
absolute paths across independent shell calls. Do not borrow another project's store.

## Contributions

Run `scripts/lesson.py record` after a task reveals a useful finding. This writes a
private structured note with version, symptom, reproduction, fix, evidence and limits.
After privacy review, `promote ID --reviewed-public` emits a Markdown file in
`references/lessons/`. Add its relative link to this index in the same commit, so
other agents can discover it through the field-lessons route. Review, test and
explicitly commit both files. Notes are not
silently inferred from private conversations and no background session scraping runs.
