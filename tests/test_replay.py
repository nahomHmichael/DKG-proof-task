import hashlib
import json

import pytest


def test_evidence_store_detects_corruption(tmp_path):
    from record_enrichment.artifacts import ArtifactStore

    store = ArtifactStore(tmp_path)
    digest = hashlib.sha256(b"evidence").hexdigest()
    assert store.put(b"evidence") == store.put(b"evidence") == digest
    assert store.read(digest) == b"evidence"
    (tmp_path / digest).write_bytes(b"modified")
    assert store.verify({"page": digest}) == ["page"]
    with pytest.raises(ValueError):
        store.read("../outside")


def test_replay_is_bound_to_record_and_source(tmp_path):
    from record_enrichment.providers.replay import ReplayProvider

    response = dict(
        founded_year="2000",
        founded_year_evidence="Founded in 2000.",
        hq_country=None,
        hq_country_evidence=None,
        description=None,
        description_evidence=None,
    )
    source = "Founded in 2000."
    fixture = tmp_path / "replay.json"
    fixture.write_text(
        json.dumps(
            {
                "a": {
                    "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
                    "response": response,
                }
            }
        )
    )
    provider = ReplayProvider(fixture)
    assert provider.extract(source, record_id="a").extraction.founded_year == "2000"
    with pytest.raises(ValueError):
        provider.extract("different text", record_id="a")
    with pytest.raises(ValueError):
        provider.extract(source, record_id="missing")
