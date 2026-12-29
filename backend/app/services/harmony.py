from typing import Any

from .ai_analysis import _heuristic_probability, _linguistic_indicators
from .audit import analyze_audit
from .validation import analyze_validation


def _level(score: float) -> str:
    if score >= 85:
        return "mükemmel"
    if score >= 70:
        return "iyi"
    if score >= 50:
        return "orta"
    return "zayıf"


async def analyze_harmony(text: str, profile: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = {"use_llm": False, "verify_dois": True, "verify_urls": True, **(profile or {})}
    audit = analyze_audit(text)
    validation = await analyze_validation(text, {"use_llm": cfg["use_llm"], "verify_dois": cfg["verify_dois"], "verify_urls": cfg["verify_urls"]})
    ind = _linguistic_indicators(text)
    heuristic = _heuristic_probability(ind)

    # Atıf başına eşleşme: 293 atıfın kaçı kaynakçada var? (tek kaynak çok atıf alabilir)
    ref_score = validation.get("citation_match_rate", round(100 * validation["matched_count"] / max(validation["in_text_citation_count"], 1), 1))
    ai_score = round((1 - heuristic) * 100, 1)
    lang_score = round(ind["kelime_cesitligi"] * 100, 1)
    word_count = ind["kelime_sayisi"]
    length_score = 100.0 if word_count >= 200 else round(word_count / 200 * 100, 1)

    dimensions = [
        {"key": "yapısal_uyum", "label": "Yapısal Uyum", "score": audit["compliance_score"], "weight": 0.3, "detail": f"Denetim uyum skoru: {audit['compliance_score']} ({audit['passed_count']}/{audit['passed_count'] + audit['failed_count']} kontrol geçti)"},
        {"key": "doğrulama_uyumu", "label": "Doğrulama Uyumu", "score": validation["verification_score"], "weight": 0.3, "detail": f"Doğrulama skoru: {validation['verification_score']} ({validation['passed_count']}/{validation['passed_count'] + validation['failed_count']} kontrol geçti)"},
        {"key": "kaynak_uyumu", "label": "Kaynak Uyumu", "score": ref_score, "weight": 0.2, "detail": f"{validation.get('citation_occurrence_matched_count', validation['matched_count'])} atıf eşleşti / {validation['in_text_citation_count']} (tek kaynak çok atıf alabilir)"},
        {"key": "ai_uyumu", "label": "AI Uyumu", "score": ai_score, "weight": 0.1, "detail": f"Sezgisel AI olasılığı {round(heuristic, 3)} → uyum {ai_score}"},
        {"key": "dil_uyumu", "label": "Dil Uyumu", "score": lang_score, "weight": 0.1, "detail": f"Kelime çeşitliliği {ind['kelime_cesitligi']} → {lang_score}"},
    ]
    overall = round(sum(d["score"] * d["weight"] for d in dimensions), 1)
    return {
        "overall_score": overall,
        "level": _level(overall),
        "dimensions": dimensions,
        "word_count": word_count,
        "ai_heuristic_probability": round(heuristic, 3),
        "audit_compliance_score": audit["compliance_score"],
        "validation_verification_score": validation["verification_score"],
        "matched_count": validation["matched_count"],
        "reference_count": validation["reference_count"],
        "in_text_citation_count": validation["in_text_citation_count"],
        "notes": [
            "Birleşik skor: yapısal %30 + doğrulama %30 + kaynak %20 + AI %10 + dil %10 ağırlıklı ortalama.",
            "Skor risk göstergesidir, kesin karar değildir.",
            "Doğrulama LLM kullanılmadan (hızlı) hesaplanır; DOI/URL kontrolleri yapılır.",
        ],
    }
