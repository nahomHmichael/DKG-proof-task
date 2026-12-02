import pytest


@pytest.mark.parametrize(
    "field,value,evidence,source,valid",
    [
        ("founded_year", "1999", "Founded in 1999.", "Founded in 1999.", True),
        ("founded_year", "2027", "Founded in 2027", "Founded in 2027", False),
        ("founded_year", "1999", "Revenue in 1999", "Revenue in 1999", False),
        ("hq_country", "Atlantis", "Headquarters in Atlantis", "Headquarters in Atlantis", False),
        (
            "hq_country",
            "United States",
            "Headquartered in United States.",
            "Headquartered in United States.",
            True,
        ),
        ("description", "We build tools.", "We build tools.", "We build tools.", True),
        ("description", "We build tools.", "We build tools.", "We Build Tools.", False),
        ("unknown", "yes", "yes", "yes", False),
    ],
)
def test_policy_rejects_unsupported_facts(field, value, evidence, source, valid):
    from record_enrichment.validation import validate

    assert validate(field, value, evidence, source, policy="v2", current_year=2026)[0] is valid


def test_updates_require_review_and_preserve_existing_description():
    from record_enrichment.schemas import Extraction, SeedRecord
    from record_enrichment.validation import decide

    seed = SeedRecord(
        record_id="a",
        organization_name="Acme",
        domain="acme.example",
        source_url="https://acme.example",
        description="Old description.",
    )
    extraction = Extraction(
        founded_year=None,
        founded_year_evidence=None,
        hq_country=None,
        hq_country_evidence=None,
        description="We build tools.",
        description_evidence="We build tools.",
    )
    rows = decide(seed, extraction, source="We build tools.", policy="v2", current_year=2026)
    assert rows[2].old_value == "Old description."
    assert rows[2].write_action == "UPDATED"
    assert rows[2].review_status == "pending"
