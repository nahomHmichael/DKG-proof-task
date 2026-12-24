import json

from fastapi.testclient import TestClient

from console import console, prepare


def test_console_workflow(tmp_path):
    run = prepare(tmp_path / "session")
    app = console(run, 8787)
    assert TestClient(app).get("/").status_code == 403
    client = TestClient(app, base_url="http://127.0.0.1:8787")
    assert client.get("/", headers={"Origin": "https://outside.example"}).status_code == 403
    config = json.JSONDecoder().raw_decode(client.get("/").text.split("const run=")[1])[0]
    path = f"/api/runs/{run.name}/records/a/reviews/founded_year"
    assert client.get(path).status_code == 401
    client.headers.update({"Authorization": "Bearer " + config["token"]})
    assert client.get(path).json() == {}
    body = dict(verdict="rejected", reason="Check source", reviewer="test", expected_version=1)
    assert client.post(path, json=body).status_code == 200
    assert client.get(path).json()["verdict"] == "rejected"
    assert client.get(f"/api/runs/{run.name}/final-values").json()[0]["founded_year"] == "2001"


def test_local_capture_uses_schema_and_discards_fixture_answers(monkeypatch, tmp_path):
    import httpx

    from console import capture
    from record_enrichment.schemas import Extraction

    def reply(self, url, *, json):
        assert str(self.base_url).rstrip('/') == "http://127.0.0.1:11434"
        assert url == "/api/generate" and json["format"] == Extraction.model_json_schema()
        assert "script" not in json["prompt"].lower()
        empty = Extraction.model_validate(dict.fromkeys(Extraction.model_fields))
        return httpx.Response(
            200, request=httpx.Request("POST", url), json={"response": empty.model_dump_json()}
        )

    monkeypatch.setattr(httpx.Client, "post", reply)
    output = tmp_path / "capture.json"
    capture("test-model", output)
    rows = json.loads(output.read_bytes())
    assert rows["a"]["response"]["founded_year"] is None
    assert rows["b"]["model"] == "test-model"
