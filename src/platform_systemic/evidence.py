"""Strict supplied provenance; availability is asserted, not notarized."""

from .common import obj, rows, stamp, text


def identified(value, maximum, empty=False):
    result = {}
    for item in rows(value, maximum, empty=empty):
        if not isinstance(item, dict) or "id" not in item:
            raise ValueError("Named object required")
        identity = text(item["id"])
        if identity in result:
            raise ValueError("Duplicate identity")
        result[identity] = item
    return result


def sources(request):
    as_of = stamp(request["as_of"])
    evidence = identified(request["sources"], 1000)
    for source in evidence.values():
        obj(source, ["id", "title", "available_at"])
        text(source["title"], 2000)
        if stamp(source["available_at"]) > as_of:
            raise ValueError("Source unavailable as of requested analysis")
    return as_of, evidence


def references(value, evidence):
    refs = rows(value, 100)
    if any(text(ref) not in evidence for ref in refs) or len(set(refs)) != len(refs):
        raise ValueError("Known unique source references required")
