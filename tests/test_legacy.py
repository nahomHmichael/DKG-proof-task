import enrich


def test_legacy_decisions_preserve_actions_and_column_order():
    record = dict(
        record_id="a",
        organization_name="Acme",
        domain="acme.example",
        founded_year="2000",
        hq_country="USA",
        description="Old sentence.",
    )
    text = "Founded in 1999. Our headquarters are in United States. We build tools."
    extraction = dict(
        founded_year="1999",
        founded_year_evidence="Founded in 1999.",
        hq_country="United States",
        hq_country_evidence="Our headquarters are in United States.",
        description="We build tools.",
        description_evidence="We build tools.",
    )
    rows = enrich.decision_rows(
        record, extraction, text, "https://acme.example", "2026-01-01", "fixed"
    )
    assert [r["write_action"] for r in rows] == ["UPDATED", "LEFT_ALONE", "INSERTED"]
    assert list(rows[0]) == [
        "record_id",
        "organization_name",
        "domain",
        "field_name",
        "old_value",
        "new_value",
        "write_action",
        "decision_reason",
        "source_url",
        "retrieved_at",
        "run_id",
        "fetch_transform",
        "extraction_transform",
        "validation_transform",
        "transform_chain",
        "evidence",
    ]
    assert rows[2]["old_value"] == ""


def test_unsupported_evidence_never_changes_seed():
    assert enrich.decide_write("2000", "1999", False, "unsupported")[0] == "LEFT_ALONE"
