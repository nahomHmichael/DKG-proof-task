import pytest


def test_load_all_records_and_reject_ambiguous_ids(tmp_path):
    from record_enrichment.seed import load_seed

    path = tmp_path / "seed.csv"
    header = "record_id,organization_name,domain,source_url\n"
    path.write_text(
        header
        + "a,Acme,acme.example,https://acme.example\nb,Beta,beta.example,https://beta.example\n"
    )
    assert [r.record_id for r in load_seed(path)] == ["a", "b"]
    for rows in [
        "a,Acme,acme.example,https://acme.example\na,Beta,beta.example,https://beta.example",
        ",Acme,acme.example,https://acme.example",
    ]:
        path.write_text(header + rows)
        with pytest.raises(ValueError):
            load_seed(path)


def test_missing_columns_and_selection(tmp_path):
    from record_enrichment.seed import load_seed

    path = tmp_path / "seed.csv"
    path.write_text("record_id\na\n")
    with pytest.raises(ValueError):
        load_seed(path)
