# Keep the skill source inside the trusted discovery root

## Sdk Version

0.0.26; installation behavior is runtime-specific

## Symptom

An external-source symlink loaded but produced a skill trust warning.

## Reproduction

Place a Git-backed skill outside the agent trusted skills root and load its entry through a symlink.

## Fix

Keep the physical Git checkout in the trusted skills root and use an optional workspace alias pointing to it. Keep nested upstream guidance under a support-only path.

## Evidence

Native skill_view loaded the installed wrapper without the earlier warning; the support-path predicate excluded the nested official skill from separate discovery.

## Limits

This qualifies the tested runtime trust path, not all agents or SDK compatibility. Do not weaken the scanner or broaden private-home permissions.
