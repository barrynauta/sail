"""Redact JSON Web Tokens issued by the local test stack (CM run 8, 20 Dec 2026).

Agent command logs (report/security/safe-chain-*.log) and suite output can hold bearer tokens of the test realm.
They are worthless outside the throwaway stack, but an export goes to a public repo, so the export step replaces
them by [REDACTED:jwt], as it replaces home paths. A token is local when its issuer host is localhost, a loopback
address or a compose service name (no dot). Any other token is left as it is, so gitleaks still stops the export.

  python3 local_jwts.py <file>...   prints how many local tokens each file holds (reads only)
"""
import base64
import json
import re
import sys
from urllib.parse import urlsplit

JWT = re.compile(r"eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]*")


def _claims(token):
    try:
        p = token.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)))
    except (ValueError, IndexError):
        return None


def local(token):
    """True when the token's issuer is the local test stack."""
    c = _claims(token)
    if not isinstance(c, dict) or not isinstance(c.get("iss"), str):
        return False
    try:
        host = urlsplit(c["iss"]).hostname or ""
    except ValueError:
        return False
    return host in ("localhost", "::1") or host.startswith("127.") or (host != "" and "." not in host and ":" not in host)


def redact(text):
    """(text with local tokens replaced, number replaced)."""
    n = 0

    def sub(m):
        nonlocal n
        if local(m.group(0)):
            n += 1
            return "[REDACTED:jwt]"
        return m.group(0)
    return JWT.sub(sub, text), n


if __name__ == "__main__":
    for f in sys.argv[1:]:
        print(f, redact(open(f, encoding="utf-8", errors="replace").read())[1])
