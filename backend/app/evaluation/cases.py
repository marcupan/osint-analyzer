"""The labelled eval set shared by the retrieval eval and the RAGAS harness.

One source of truth: each case carries the question, a reference answer (for RAGAS)
and the fixture documents that actually contain the answer (for retrieval metrics).
Documents are labelled by `source_uri`, not chunk id: chunk ids embed a random
`Document.id`, so they change on every ingest, while fixture URIs are stable.
"""

import json
from pathlib import Path

from pydantic import BaseModel

from app.models.document import Document, SourceType

# backend/app/evaluation/cases.py -> backend/scripts/fixtures/
CORPUS_PATH = (
    Path(__file__).resolve().parents[2] / "scripts" / "fixtures" / "osint_eval_corpus.json"
)

_DOC_CONTRACT = "osint-fixture://doc-1-arcbridge-contract"
_DOC_AIS_GAP = "osint-fixture://doc-2-solen-pathfinder-ais-gap"
_DOC_CTO = "osint-fixture://doc-3-voss-cto-appointment"
_DOC_INTRUSION = "osint-fixture://doc-4-draymoor-intrusion"
_DOC_IMAGERY = "osint-fixture://doc-5-northbay-imagery"
_DOC_EXPO = "osint-fixture://doc-6-aegis-bramble-launch"


class EvalCase(BaseModel):
    """One labelled question: reference answer + the documents that support it."""

    question: str
    ground_truth: str
    relevant_sources: list[str]


def load_corpus(path: Path = CORPUS_PATH) -> list[Document]:
    """Load the fixture OSINT corpus and wrap each entry as a `Document`."""

    raw: list[dict[str, str]] = json.loads(path.read_text(encoding="utf-8"))

    return [
        Document(
            source_type=SourceType.TEXT,
            source_uri=item["source_uri"],
            title=item["title"],
            raw_content=item["content"],
        )
        for item in raw
    ]


# Grounded in the fixture corpus — six fictional OSINT reports threaded through the
# same fictional "Kestrel-VI" program so retrieval has real cross-document signal.
EVAL_CASES: list[EvalCase] = [
    EvalCase(
        question=(
            "What system did Arcbridge Defense Systems agree to supply to Task Force "
            "Halcyon, and what was the contract worth?"
        ),
        ground_truth=(
            "Arcbridge Defense Systems agreed to supply the Kestrel-VI loitering "
            "munition system to Task Force Halcyon under a $42 million contract "
            "announced on 14 March 2026."
        ),
        relevant_sources=[_DOC_CONTRACT],
    ),
    EvalCase(
        question=(
            "When is the first batch of Kestrel-VI units due for delivery, and how "
            "many units does it include?"
        ),
        ground_truth=(
            "The first batch of 300 Kestrel-VI units is scheduled for delivery in September 2026."
        ),
        relevant_sources=[_DOC_CONTRACT],
    ),
    EvalCase(
        question=(
            "What unusual behavior did the MV Solen Pathfinder show near the Port of "
            "Veyra, and what do analysts believe it indicates?"
        ),
        ground_truth=(
            "On 2 April 2026 the MV Solen Pathfinder disabled its AIS transponder for "
            "eleven hours about 40 nautical miles off the Port of Veyra; analysts "
            "assess with low-to-medium confidence this is consistent with transferring "
            "components for the Kestrel-VI program."
        ),
        relevant_sources=[_DOC_AIS_GAP],
    ),
    EvalCase(
        question=(
            "Who is Solen Robotics' new Chief Technology Officer, and where did she "
            "previously work?"
        ),
        ground_truth=(
            "Elena Voss became Solen Robotics' Chief Technology Officer effective "
            "1 May 2026; she previously led the autonomous-systems division at "
            "Arcbridge Defense Systems for six years."
        ),
        relevant_sources=[_DOC_CTO],
    ),
    EvalCase(
        question=(
            "What happened during the intrusion attempt at Draymoor Naval Base, and "
            "which systems were targeted?"
        ),
        ground_truth=(
            "On 19 April 2026, Draymoor Naval Base's security team detected and "
            "contained an intrusion attempt attributed with medium confidence to the "
            "group GreyTide; it targeted logistics scheduling systems, not classified "
            "networks, and no operational data was confirmed exfiltrated."
        ),
        relevant_sources=[_DOC_INTRUSION],
    ),
    EvalCase(
        question=(
            "What changes does satellite imagery show at the Northbay Logistics Hub "
            "between March and April 2026?"
        ),
        ground_truth=(
            "Between the 3 March and 27 April 2026 satellite passes, two new "
            "hangar-sized structures were completed at the Northbay Logistics Hub and "
            "vehicle density in the eastern storage yard roughly doubled, consistent "
            "with expanding storage capacity for the Kestrel-VI program."
        ),
        relevant_sources=[_DOC_IMAGERY],
    ),
    EvalCase(
        question=(
            "What new product did Arcbridge Defense Systems unveil at the Veyra "
            "Defense Expo, and who is the launch customer?"
        ),
        ground_truth=(
            "Arcbridge Defense Systems unveiled the Aegis Bramble counter-drone "
            "system at the Veyra Defense Expo on 9 May 2026, with Task Force Halcyon "
            "listed as the launch customer."
        ),
        relevant_sources=[_DOC_EXPO],
    ),
    EvalCase(
        question=(
            "Which organizations are connected to the Kestrel-VI program across these reports?"
        ),
        ground_truth=(
            "Arcbridge Defense Systems (manufacturer), Task Force Halcyon "
            "(customer/operator), Kestrel Maritime Group (vessel operator possibly "
            "transporting components), and the Northbay Logistics Hub (expanding "
            "storage capacity) are all connected to the Kestrel-VI program."
        ),
        # Multi-hop: the answer needs all three documents, so recall@k matters here.
        relevant_sources=[_DOC_CONTRACT, _DOC_AIS_GAP, _DOC_IMAGERY],
    ),
]
