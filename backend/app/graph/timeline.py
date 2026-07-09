"""Extract and sort DATE entities to build a document timeline."""

from app.models.entity import Entity


def build_timeline(entities: list[Entity]) -> list[dict[str, str]]:
    """Return sorted list of {"date": ..., "event": ..., "source": ...} dicts.

    Filters for DATE entities, attempts ISO-8601 normalization, then sorts
    chronologically. Non-parseable dates are included with original string.
    """
    # TODO: Task 13
    raise NotImplementedError
