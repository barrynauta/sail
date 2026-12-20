"""local_jwts: tokens of the test stack are redacted at export, others are kept for gitleaks (CM run 8, 20 Dec 2026)."""
import base64
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import local_jwts  # noqa: E402


def jwt(iss):
    part = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")
    return f"{part({'alg': 'RS256', 'typ': 'JWT'})}.{part({'iss': iss, 'sub': 'x'})}.c2lnbmF0dXJlLXZhbHVl"


class LocalJwts(unittest.TestCase):
    def test_localhost_issuer_is_redacted(self):
        t = f"Authorization: Bearer {jwt('http://localhost:8593/realms/simpl')} done"
        out, n = local_jwts.redact(t)
        self.assertEqual(n, 1)
        self.assertEqual(out, "Authorization: Bearer [REDACTED:jwt] done")

    def test_loopback_and_compose_service_are_local(self):
        for iss in ("http://127.0.0.1:8080/realms/a", "http://keycloak:8080/realms/simpl", "https://[::1]/r"):
            self.assertEqual(local_jwts.redact(jwt(iss))[1], 1, iss)

    def test_public_issuer_is_kept(self):
        t = jwt("https://iam.example.eu/realms/simpl")
        self.assertEqual(local_jwts.redact(t), (t, 0))

    def test_not_a_jwt_is_kept(self):
        t = "eyJhbGciOi.notbase64!.x and eyJ only"
        self.assertEqual(local_jwts.redact(t), (t, 0))


class Allowlist(unittest.TestCase):
    def test_logs_under_report_security_are_scanned(self):
        import re
        import tomllib
        cfg = tomllib.loads((Path(__file__).parent.parent / "guidelines/gitleaks.toml").read_text())
        pats = [re.compile(p) for p in cfg["allowlist"]["paths"]]
        hit = lambda p: any(x.search(p) for x in pats)
        self.assertFalse(hit("report/security/safe-chain-write_code.log"))
        self.assertFalse(hit("report/security/fix-round.md"))
        for p in ("report/security/final/semgrep.json", "report/security/after-fix/opengrep.json",
                  "report/security/before-fix/counts.json", "report/security/sonar/sonar.json"):
            self.assertTrue(hit(p), p)


if __name__ == "__main__":
    unittest.main()
