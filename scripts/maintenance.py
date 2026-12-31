"""One six-hour maintenance gate: SDK release and audited guidance are independent."""
import argparse
import json
from pathlib import Path
import subprocess
import tarfile

from common import save_json, state_dir
import release
import upstream


def branch(action):
    try:
        return action()
    except (ValueError, KeyError, TypeError, AttributeError, EOFError, OSError, RuntimeError, tarfile.TarError, subprocess.SubprocessError) as error:
        # Only deliberately sanitized domain messages leave the host.
        message = str(error) if isinstance(error, (ValueError, RuntimeError)) else type(error).__name__
        return {"status": "blocked", "error": message}


def check(root=upstream.ROOT, state=None):
    state = Path(state) if state else state_dir()
    sdk = branch(lambda: release.maintain(state=state))
    def guidance():
        with upstream.locked(state):
            return upstream.check(root=root, state=state)
    guide = branch(guidance)
    blocked = any(result["status"] == "blocked" for result in [sdk, guide])
    wake = blocked or sdk["status"] == "updated" or bool(guide.get("wakeAgent"))
    result = {"wakeAgent": wake, "status": "blocked" if blocked else "changes" if wake else "unchanged",
              "sdk": sdk, "guidance": guide}
    save_json(state / "maintenance-last-check.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    # A branch failure must reach the agent's admitted recovery/report phase,
    # not fail before prompt admission. Neither branch failure masks the other.
    print(json.dumps(check(), ensure_ascii=False))


if __name__ == "__main__":
    main()
