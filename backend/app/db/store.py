# Basit bellek içi depo (ileride PostgreSQL/SQLite'a taşınır)
_documents: dict[str, dict] = {}


def add_document(rec: dict) -> None:
    _documents[rec["id"]] = rec


def get_document(doc_id: str) -> dict | None:
    return _documents.get(doc_id)


def next_id() -> str:
    return f"doc_{len(_documents) + 1}"
