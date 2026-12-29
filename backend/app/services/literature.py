import asyncio
import statistics
from collections import Counter

import httpx


def _abstract_from_inverted(inv: dict | None) -> str | None:
    if not inv:
        return None
    words: list[tuple[int, str]] = []
    for word, positions in inv.items():
        for pos in positions:
            words.append((pos, word))
    words.sort()
    return " ".join(w for _, w in words) or None


async def _fetch_semantic_scholar(client: httpx.AsyncClient, doi: str | None) -> dict | None:
    if not doi:
        return None
    doi = doi.removeprefix("https://doi.org/")
    try:
        r = await client.get(
            f"https://api.semanticscholar.org/graph/v1/paper/{doi}",
            params={
                "fields": "title,year,authors,citationCount,abstract,externalIds,venue,publicationTypes,isOpenAccess"
            },
            timeout=10,
        )
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


async def _fetch_crossref(client: httpx.AsyncClient, doi: str | None) -> dict | None:
    if not doi:
        return None
    doi = doi.removeprefix("https://doi.org/")
    try:
        r = await client.get(f"https://api.crossref.org/works/{doi}", timeout=10)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


async def search_literature(query: str, limit: int = 10, from_year: int | None = None) -> dict:
    """OpenAlex ile arama + Semantic Scholar / CrossRef zenginleştirme.

    Sadece listeleme değil: atıf dağılımı, açık erişim oranı, yıl kapsamı,
    yayın türleri, en sık yazarlar ve konu dağılımı hesaplanır.
    """
    # Varsayılan sıralama: alaka (search relevance) — atıf sıralaması
    # alakasız çok atıflı makaleleri öne çıkarır, bu yüzden kullanılmaz.
    params: dict = {"search": query, "per-page": limit, "mailto": "ders-projesi@ornek"}
    if from_year:
        params["filter"] = f"from_publication_date:{from_year}-01-01"

    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get("https://api.openalex.org/works", params=params)
        if r.status_code != 200:
            raise RuntimeError(f"OpenAlex hatası: {r.status_code} {r.text[:200]}")
        data = r.json()
        works = data.get("results", [])

        enriched = await asyncio.gather(
            *[_fetch_semantic_scholar(client, w.get("doi")) for w in works],
            *[_fetch_crossref(client, w.get("doi")) for w in works],
        )
        # gather sırası: önce Semantic Scholar sonuçları, sonra CrossRef
        ss_results = enriched[: len(works)]
        cr_results = enriched[len(works):]

    papers = []
    for w, ss, cr in zip(works, ss_results, cr_results):
        loc = w.get("primary_location") or {}
        source = (loc.get("source") or {}).get("display_name")
        venue = (ss or {}).get("venue", {}).get("name") if isinstance((ss or {}).get("venue"), dict) else None
        topics = [
            t.get("display_name")
            for t in (w.get("topics") or [])[:3]
            if t.get("display_name")
        ]
        papers.append({
            "title": w.get("title") or w.get("display_name") or "",
            "year": w.get("publication_year"),
            "authors": [a.get("author", {}).get("display_name") for a in (w.get("authorships") or []) if a.get("author", {}).get("display_name")],
            "doi": (w.get("doi") or "").removeprefix("https://doi.org/") or None,
            "cited_by_count": w.get("cited_by_count", 0),
            "semantic_scholar_citation_count": (ss or {}).get("citationCount"),
            "open_access": bool((w.get("open_access") or {}).get("is_oa")),
            "source": source or venue,
            "type": (cr or {}).get("type") or w.get("type"),
            "publisher": (cr or {}).get("publisher"),
            "abstract": _abstract_from_inverted(w.get("abstract_inverted_index")),
            "topics": topics,
            "url": w.get("doi") and f"https://doi.org/{w['doi'].removeprefix('https://doi.org/')}",
            "openalex_url": w.get("id"),
        })

    citations = sorted(p["cited_by_count"] for p in papers)
    years = [p["year"] for p in papers if p["year"]]
    author_counts = Counter()
    for p in papers:
        for a in p["authors"]:
            author_counts[a] += 1
    topic_counts = Counter()
    for p in papers:
        for t in p["topics"]:
            topic_counts[t] += 1

    type_counts = Counter(p["type"] for p in papers if p["type"])
    oa_count = sum(1 for p in papers if p["open_access"])

    # Yıl boşlukları: en eski ile en yeni yıl arasında sonuç bulunmayan yıllar
    year_gaps = []
    if years and len(years) > 1:
        present = set(years)
        year_gaps = [y for y in range(min(years), max(years) + 1) if y not in present]

    insights: dict = {
        "total_found": len(papers),
        "median_citations": statistics.median(citations) if citations else 0,
        "mean_citations": round(sum(citations) / len(citations), 2) if citations else 0,
        "most_cited": papers[0] if papers else None,
        "open_access_ratio": round(oa_count / len(papers), 3) if papers else 0,
        "year_range": [min(years), max(years)] if years else None,
        "year_gaps": year_gaps,
        "type_distribution": dict(type_counts),
        "top_authors": dict(author_counts.most_common(5)),
        "top_topics": dict(topic_counts.most_common(5)),
        "recent_share": round(sum(1 for y in years if y >= (max(years) - 4 if years else 0)) / len(years), 3) if years else 0,
    }

    return {"query": query, "papers": papers, "insights": insights}
