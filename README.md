# Blood agent skill

A portable operations layer around [the official Blood skill](https://github.com/anomalyco/blood/tree/HEAD/skills/blood).
Not a fork of the language, not an SDK distribution, and not a replacement manual.

## Install

```sh
git clone --recurse-submodules --shallow-submodules https://github.com/evgyur/blood.git
cd blood
python3 scripts/validate.py
python3 -m unittest discover -s tests -v
```

Register or symlink this directory as **one** `blood` skill in your agent's skill
root. `references/upstream` is support material, not another enabled skill. The
upstream repository is a real pinned gitlink; a sparse checkout of `skills/blood`
is sufficient and saves space. Do not execute upstream hooks/installers on refresh.

## Reuse one SDK

Create a private host registry at `${XDG_CONFIG_HOME:-$HOME/.config}/blood-skill/local.json`:

```json
{
  "default_version": "0.0.26",
  "sdks": {"0.0.26": "/absolute/shared/blood-sdk/0.0.26"},
  "private_guide": "/absolute/private/host-guide.md"
}
```

Then run `python3 scripts/sdk.py --version 0.0.26`. No registry? Discovery also checks
`$HOME/.cache/blood-sdk/VERSION`, `$HOME/.blood/toolchains/VERSION` and an existing
`blood` on PATH. Pass `--config PATH` or `BLOOD_SKILL_CONFIG` for another host registry.
The returned SDK must contain both `blood` and `share/skill/SKILL.md`. The project
chooses its version; the registry default is only for new experiments. Multiple
agents with permission to that SDK use the same files. No credentials or host
paths are required in Git; do not broaden Unix access to private homes implicitly.

## Field experience

```sh
python3 scripts/lesson.py record --title 'Short reproducible finding' \
  --sdk-version 0.0.26 --symptom 'What failed' --reproduction 'Minimal synthetic steps' \
  --fix 'What worked' --evidence 'Test command and observed result' --limits 'What is not established'
python3 scripts/lesson.py promote LESSON_ID --reviewed-public
```

Recording is private by default. Promotion creates a public Markdown candidate;
it does not commit or push, and a pattern scan is only a guard, not a privacy audit.
Review the generated file before explicit staging. Sanitized lessons travel with
the skill; secrets and populated host guides never do.

## Upstream refresh

`python3 scripts/upstream.py check` is a deterministic pre-agent gate: unchanged
returns `wakeAgent:false`, errors return an explicit blocked packet. Changed source
stays pending until a maintainer reads `review --expected SHA`, audits its exact
skill/license diff, then runs `apply --expected SHA --reviewed DIFF_SHA256`.
Apply validates, commits only the gitlink/manifest and verifies remote main after
push. It never updates the SDK, runs upstream code or rewrites our own lessons.
A six-hour Hermes schedule can use `templates/cron-prompt.txt` and a host-local
launcher; see [maintenance](references/maintenance.md). No GitHub Actions required.

## License

This wrapper is MIT. Official upstream code retains Anomaly's MIT license in the
submodule. See [LICENSE](LICENSE), [provenance](references/upstream.json) and the
upstream `LICENSE`. Private host configuration is not part of this distribution.
