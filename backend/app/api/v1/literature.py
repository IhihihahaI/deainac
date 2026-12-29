from fastapi import APIRouter, Query

from ...services.literature import search_literature
from ...models.schemas import LiteratureResult

router = APIRouter(prefix="/api/v1/literature", tags=["literature"])


@router.get("/search", response_model=LiteratureResult)
async def literature_search(
    q: str = Query(..., min_length=2),
    limit: int = Query(10, ge=1, le=25),
    from_year: int | None = Query(None),
):
    return await search_literature(q, limit, from_year)
