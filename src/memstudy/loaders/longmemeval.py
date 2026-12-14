"""LongMemEval-S loader: 500 questions, one haystack (history) per question."""

from __future__ import annotations

import json
from pathlib import Path

from memstudy.schema import History, Item, Session, Turn

BENCH = "longmemeval"


def load_longmemeval(path: Path) -> tuple[dict[str, History], list[Item]]:
    raw = json.loads(Path(path).read_text())
    histories: dict[str, History] = {}
    items: list[Item] = []
    for entry in raw:
        qid = str(entry["question_id"])
        # Sessions are labelled by position (1, 2, ...), never by the dataset's id: evidence
        # sessions have ids starting "answer_", and render_session prints the label to the reader.
        sessions = [
            Session(
                session_id=str(n),
                timestamp=date,
                turns=[Turn(speaker=m["role"], text=m["content"]) for m in turns],
            )
            for n, (date, turns) in enumerate(
                zip(entry["haystack_dates"], entry["haystack_sessions"], strict=True), start=1
            )
        ]
        if len(sessions) != len(entry["haystack_session_ids"]):
            raise ValueError(f"{qid}: session ids and sessions differ in length")
        position = {str(sid): str(n) for n, sid in enumerate(entry["haystack_session_ids"], start=1)}
        histories[qid] = History(history_id=qid, bench=BENCH, sessions=sessions)
        items.append(
            Item(
                item_id=qid,
                bench=BENCH,
                history_id=qid,
                category=str(entry["question_type"]),
                question=entry["question"],
                gold=str(entry["answer"]),
                question_date=entry.get("question_date"),
                meta={
                    "abstention": qid.endswith("_abs"),
                    "evidence_session_ids": [str(x) for x in entry.get("answer_session_ids", [])],
                    "evidence_sessions": [
                        position[str(x)] for x in entry.get("answer_session_ids", []) if str(x) in position
                    ],
                },
            )
        )
    return histories, items
