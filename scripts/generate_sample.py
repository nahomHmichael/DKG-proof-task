import csv
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "data" / "sample"
root.mkdir(parents=True, exist_ok=True)
cases = {
    "a": (
        "Alder Instruments",
        "Founded in 2000. We build instruments.",
        "2001",
        "2000",
        "Founded in 2000.",
        None,
        None,
        "We build instruments.",
    ),
    "b": (
        "Birch Instruments",
        "We have an office in Canada.",
        "",
        None,
        None,
        "Canada",
        "We have an office in Canada.",
        None,
    ),
}
replay = {}
with (root / "seed.csv").open("w", encoding="utf-8", newline="") as handle:
    writer = csv.writer(handle, lineterminator="\n")
    writer.writerow(["record_id", "organization_name", "domain", "source_url", "founded_year"])
    for key, (
        name,
        text,
        old,
        year,
        year_quote,
        country,
        country_quote,
        description,
    ) in cases.items():
        domain = f"{key}.example"
        writer.writerow([key, name, domain, f"https://{domain}", old])
        replay[key] = {
            "html": f"<main><p>{text}</p></main>",
            "source_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "response": dict(
                founded_year=year,
                founded_year_evidence=year_quote,
                hq_country=country,
                hq_country_evidence=country_quote,
                description=description,
                description_evidence=description,
            ),
        }
(root / "replay.json").write_bytes((json.dumps(replay, indent=2, sort_keys=True) + "\n").encode())
