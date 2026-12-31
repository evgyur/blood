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

## Six-hour SDK and guidance maintenance

`python3 scripts/maintenance.py` checks both the latest stable SDK and official
guidance on every tick. A new compiler archive is verified against matching official
stable-channel/GitHub digests, qualified in an isolated project, then registered as
the shared default. Existing project pins, old SDKs and version mappings stay intact.
No SDK is installed per agent or per task. Healthy unchanged checks are model-free.

The independent `scripts/upstream.py` branch keeps changed source pending until a
maintainer audits `review --expected SHA`, then runs
`apply --expected SHA --reviewed DIFF_SHA256`. It commits only gitlink/manifest and
verifies remote main. Dirty documentation blocks that publication, not SDK updates;
compiler failures likewise cannot hide guidance status. Use the existing six-hour
Hermes job with `templates/cron-prompt.txt`; see
[maintenance](references/maintenance.md). No GitHub Actions or second scheduler.

## License

This wrapper is MIT. Official upstream code retains Anomaly's MIT license in the
submodule. See [LICENSE](LICENSE), [provenance](references/upstream.json) and the
upstream `LICENSE`. Private host configuration is not part of this distribution.
