"""Block commits and pushes that would publish secrets (API keys, Wi-Fi passwords).

Run by the git hooks in .githooks/ (enable once per clone: git config core.hooksPath .githooks):
  python tools/check_secrets.py pre-commit      # scans the staged changes
  python tools/check_secrets.py pre-push        # scans every commit about to be pushed (refs on stdin)

It looks for:
  - files that must never be committed: src/config.py, camera/*/secrets.h, .env
  - OpenAI-style keys (sk-...) and other common token shapes
  - the real values of WIFI_PASSWORD / OPENAI_API_KEY / SETUP_AP_PASSWORD from your local src/config.py
Found values are never printed, only where they are.
Bypass in an emergency (not recommended): git commit --no-verify / git push --no-verify
"""
import os
import re
import subprocess
import sys

ROOT = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip() or "."

FORBIDDEN_FILES = [
    re.compile(r"(^|/)src/config\.py$"),
    re.compile(r"(^|/)camera/[^/]+/secrets\.h$"),
    re.compile(r"(^|/)\.env(\..*)?$"),
]
PATTERNS = [
    ("OpenAI API key", re.compile(r"sk-(proj-|svcacct-|admin-)?[A-Za-z0-9_\-]{20,}")),
    ("Anthropic API key", re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}")),
    ("GitHub token", re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}")),
    ("Google API key", re.compile(r"AIza[0-9A-Za-z_\-]{35}")),
    ("AWS access key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
]
LOCAL_SECRET_NAMES = ("WIFI_PASSWORD", "OPENAI_API_KEY", "SETUP_AP_PASSWORD")
ZERO = "0" * 40


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, cwd=ROOT)
    return r.stdout.decode("utf-8", "replace")


def local_secrets():
    """Real secret values from the git-ignored src/config.py (length >= 8 only)."""
    vals = {}
    try:
        src = open(os.path.join(ROOT, "src", "config.py"), encoding="utf-8").read()
    except OSError:
        return vals
    for name in LOCAL_SECRET_NAMES:
        m = re.search(r"^%s\s*=\s*([\"'])([^\"'\n]+)\1" % name, src, re.M)
        if m and len(m.group(2)) >= 8:
            vals[name] = m.group(2)
    return vals


def scan_diff(diff, where):
    """Return problems found in the added lines of a unified diff."""
    problems = []
    secrets = local_secrets()
    path = "?"
    for line in diff.splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else line[4:]
            if any(p.search(path) for p in FORBIDDEN_FILES):
                problems.append("%s: file %s must never be committed (it holds secrets)" % (where, path))
            continue
        if not line.startswith("+") or line.startswith("+++"):
            continue
        text = line[1:]
        for label, rx in PATTERNS:
            if rx.search(text):
                problems.append("%s: %s in %s" % (where, label, path))
        for name, val in secrets.items():
            if val in text:
                problems.append("%s: the real value of %s (from src/config.py) in %s" % (where, name, path))
    return problems


def pre_commit():
    return scan_diff(git("diff", "--cached", "--no-color", "-U0", "--no-ext-diff", "--text"), "staged")


def pre_push():
    problems = []
    for line in sys.stdin.read().splitlines():
        parts = line.split()
        if len(parts) < 4 or parts[1] == ZERO:  # branch deletion
            continue
        local_sha, remote_sha = parts[1], parts[3]
        if remote_sha == ZERO:
            revs = git("rev-list", local_sha, "--not", "--remotes").split()
        else:
            revs = git("rev-list", "%s..%s" % (remote_sha, local_sha)).split()
        for rev in revs:
            diff = git("show", "--no-color", "-U0", "--format=", "--text", "--first-parent", rev)
            problems += scan_diff(diff, "commit " + rev[:8])
    return problems


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "pre-commit"
    problems = pre_push() if mode == "pre-push" else pre_commit()
    if problems:
        print("\n[check_secrets] BLOCKED: this %s would publish secrets:" % mode, file=sys.stderr)
        for p in dict.fromkeys(problems):
            print("  - " + p, file=sys.stderr)
        print("Move secrets to src/config.py (git-ignored) or camera/*/secrets.h, then try again.\n",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
