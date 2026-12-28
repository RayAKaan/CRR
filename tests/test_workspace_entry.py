from fastapi.testclient import TestClient

from scripts.recipient_demo import open_demo


def test_operator_entry_and_retry(tmp_path):
    engine, app, keys = open_demo(tmp_path / "entry.db", False)
    try:
        with TestClient(app) as client:
            for query, destination in [
                ("", ""),
                ("?start=offer", "offer"),
                ("?start=need", "need"),
                ("?network=1", "network_en"),
                ("?network=1&ar=1", "network_ar"),
            ]:
                page = client.get("/workspace/login" + query)
                assert page.status_code == 200
                assert "/workspace/logout" not in page.text
                assert "/workspace/value-scan" not in page.text
                field = f'name="destination" value="{destination}"'
                assert field in page.text
                rtl = destination == "network_ar"
                assert ('dir="rtl"' in page.text) == rtl
                failed = client.post(
                    "/workspace/login",
                    data={"api_key": "bad-secret", "destination": destination, "ar": str(int(rtl))},
                )
                assert failed.status_code == 401
                assert field in failed.text and "bad-secret" not in failed.text
                assert ('dir="rtl"' in failed.text) == rtl
                assert 'role="alert"' in failed.text
            assert client.post("/workspace/login", json=[]).status_code == 400
            response = client.post(
                "/workspace/login",
                data={"api_key": keys["operator"], "destination": "https://invalid.example"},
            )
            assert response.url.path == "/workspace"
            assert "/workspace/value-scan" not in response.text
    finally:
        engine.dispose()
