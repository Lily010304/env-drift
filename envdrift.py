"""Compare .env files across environments without printing any value."""
import hashlib
import re
import sys
from pathlib import Path

LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_]\w*)\s*=\s*(.*?)\s*$")
USE = re.compile(r"""(?:os\.environ(?:\.get)?[\[(]\s*["']|os\.getenv\(\s*["']|process\.env\.)([A-Za-z_]\w*)""")
PLACEHOLDER = re.compile(r"^(changeme|change-me|todo|xxx+|<.*>|your[-_].*|replace.*)$", re.I)
SENSITIVE = re.compile(r"(SECRET|TOKEN|PASSWORD|KEY|PRIVATE|DATABASE_URL)", re.I)


def parse(text):
    out = {}
    for line in text.splitlines():
        m = LINE.match(line)
        if m and not line.lstrip().startswith("#"):
            value = m.group(2)
            if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            out[m.group(1)] = value
    return out


def used_in_code(sources):
    return {name for text in sources for name in USE.findall(text)}


def check(envs, used=()):
    """envs: {name: {key: value}}. Returns sorted (problem, key, detail)."""
    findings = []
    keys = set().union(*envs.values()) if envs else set()
    for key in sorted(keys | set(used)):
        missing = [e for e, v in envs.items() if key not in v]
        if missing:
            findings.append(("missing", key, ", ".join(missing)))
        seen = {}
        for env, values in envs.items():
            if key not in values:
                continue
            value = values[key]
            if not value:
                findings.append(("empty", key, env))
            elif PLACEHOLDER.match(value):
                findings.append(("placeholder", key, env))
            elif SENSITIVE.search(key):
                digest = hashlib.sha256(value.encode()).hexdigest()
                seen.setdefault(digest, []).append(env)
        for names in seen.values():
            if len(names) > 1:
                findings.append(("shared secret", key, ", ".join(names)))
        if used and key not in used:
            findings.append(("unused", key, "no reference in code"))
    return findings


def main(argv):
    if not argv:
        print("usage: envdrift.py ENV_FILE... [--code DIR]")
        return 2
    code = []
    if "--code" in argv:
        i = argv.index("--code")
        root = Path(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
        code = [p.read_text(errors="ignore") for p in root.rglob("*")
                if p.suffix in {".py", ".js", ".ts", ".tsx", ".jsx"} and "node_modules" not in p.parts]
    envs = {Path(f).name: parse(Path(f).read_text(encoding="utf-8")) for f in argv}
    findings = check(envs, used_in_code(code))
    for problem, key, detail in findings:
        print(f"{problem:<14} {key:<24} {detail}")
    print(f"{len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
