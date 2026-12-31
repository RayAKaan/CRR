"""Release probes exercise the actual protected pages with synthetic identities."""

from fastapi.testclient import TestClient
from test_nazmak_release import ORIGIN
from test_nazmak_release import configured as configured

from crr import nazmak
from scripts import nazmak_preview, staging_probe


def test_probe_uses_no_credentials_in_browser(configured, monkeypatch):
    monkeypatch.setenv("CRR_INVITED_PREVIEW", "1")
    nazmak_preview.initialize()
    engine, app = nazmak_preview.open_preview()
    provider = app.state.nazmak
    try:
        with TestClient(app, base_url=ORIGIN, follow_redirects=False) as client:

            def local(host, path, headers):
                assert host == "preview.test" and not headers
                response = client.get(path)
                return response.status_code, response.headers, response.content

            def settings(self, path):
                assert path == "settings"
                return {"external": {"email": True}}

            monkeypatch.setattr(staging_probe, "fetch", local)
            monkeypatch.setattr(nazmak.Provider, "call", settings)
            result = staging_probe.check(provider, samples=2)
            assert not result["holds"]
            assert len(result["sample_p95_ms"]) == 7
            assert all(x >= 0 for x in result["sample_p95_ms"].values())
    finally:
        engine.dispose()


def test_probe_detects_drift(configured, monkeypatch):
    provider = nazmak.configuration()
    monkeypatch.setattr(nazmak.Provider, "call", lambda *a: {})
    monkeypatch.setattr(staging_probe, "fetch", lambda *a: (200, {}, b"wrong page"))
    result = staging_probe.check(provider, samples=1)
    assert "/workspace" in result["holds"]
    assert "response policy" in result["holds"]
    assert "email provider" in result["holds"]
    assert provider.key not in str(result)
