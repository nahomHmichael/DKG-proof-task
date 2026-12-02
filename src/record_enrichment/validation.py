import re

import pycountry

from .schemas import FIELDS, Decision, Extraction, SeedRecord


def normalize(value: str | None) -> str:
    return " ".join((value or "").split())


def country(value: str) -> str:
    aliases = {
        "usa": "United States",
        "us": "United States",
        "uk": "United Kingdom",
        "united states of america": "United States",
    }
    value = aliases.get(value.casefold().replace(".", ""), value)
    try:
        return pycountry.countries.lookup(value).name
    except LookupError:
        return ""


def validate(
    field: str, value: str, evidence: str, source: str, *, policy: str, current_year: int
) -> tuple[bool, str]:
    if policy == "v1":
        from .legacy import validate_evidence

        return validate_evidence(field, value, evidence, source)
    if policy != "v2":
        raise ValueError("unknown policy")
    value, evidence, source = map(normalize, (value, evidence, source))
    if field not in FIELDS or not value or not evidence or evidence not in source:
        return False, "unsupported value or evidence"
    if field == "founded_year":
        if not re.fullmatch(r"\d{4}", value) or not 1800 <= int(value) <= current_year:
            return False, "year outside supported range"
        if not re.search(r"\b" + re.escape(value) + r"\b", evidence) or not re.search(
            r"\b(founded|founding|established)\b", evidence, re.I
        ):
            return False, "no explicit founding evidence"
    if field == "hq_country":
        if not country(value) or not re.search(r"\b(headquarters|headquartered)\b", evidence, re.I):
            return False, "no explicit headquarters evidence"
        if not re.search(r"(?<!\w)" + re.escape(value) + r"(?!\w)", evidence, re.I):
            return False, "country missing from evidence"
    if field == "description":
        if len(value.split()) > 35 or value[-1] not in ".!?" or value not in evidence:
            return False, "description must be a short verbatim sentence in evidence"
    return True, "accepted: deterministic validation passed"


def decide(
    record: SeedRecord, extraction: Extraction, *, source: str, policy: str, current_year: int
) -> list[Decision]:
    if policy == "v1":
        from .legacy import decision_rows

        return [
            Decision(**row, policy_version="v1")
            for row in decision_rows(
                record.model_dump(), extraction.model_dump(), source, record.source_url, "", ""
            )
        ]
    decisions = []
    for field in FIELDS:
        old = normalize(getattr(record, field))
        value = normalize(getattr(extraction, field))
        evidence = normalize(getattr(extraction, field + "_evidence"))
        valid, reason = validate(
            field, value, evidence, source, policy=policy, current_year=current_year
        )
        equal = (country(old) == country(value)) if field == "hq_country" else old == value
        action = "LEFT_ALONE" if not valid or equal else ("UPDATED" if old else "INSERTED")
        start = normalize(source).find(evidence) if valid else -1
        decisions.append(
            Decision(
                record_id=record.record_id,
                organization_name=record.organization_name,
                domain=record.domain,
                field_name=field,
                old_value=old,
                new_value=value,
                write_action=action,
                decision_reason=reason,
                source_url=record.source_url,
                evidence=evidence,
                review_status="pending"
                if action == "UPDATED"
                else ("accepted" if action == "INSERTED" else "not_required"),
                evidence_span=(start, start + len(evidence)) if valid else None,
            )
        )
    return decisions
