import re
from ..core.llm import LLMClient
from ..models.schemas import AIProbabilityResult

# Basit dilsel göstergeler (yerel, LLM bağımsız)
def _linguistic_indicators(text: str) -> dict:
    words = re.findall(r"\S+", text)
    sentences = re.split(r"[.!?]+", text)
    sentences = [s for s in sentences if s.strip()]
    avg_sentence_len = len(words) / max(len(sentences), 1)
    long_words = sum(1 for w in words if len(re.sub(r"[^\wğüşöçıİĞÜŞÖÇ]", "", w)) >= 10)
    long_word_ratio = long_words / max(len(words), 1)
    # Düşük varyasyon (tekrarlı kelime kullanımı)
    unique = len(set(w.lower() for w in words))
    lexical_diversity = unique / max(len(words), 1)
    punctuation_density = sum(1 for c in text if c in ",;:—-") / max(len(words), 1)
    # Kullanıcıya Türkçe gösterilecek gösterge adları (değerler aynı ölçüm)
    return {
        "kelime_sayisi": len(words),
        "cumle_sayisi": len(sentences),
        "ortalama_cumle_uzunlugu": round(avg_sentence_len, 2),
        "uzun_kelime_orani": round(long_word_ratio, 3),
        "kelime_cesitligi": round(lexical_diversity, 3),
        "noktalama_yogunlugu": round(punctuation_density, 3),
    }


def _heuristic_probability(ind: dict) -> float:
    score = 0.0
    # Uzun, düzgün cümleler + düşük kelime çeşitliliği + yüksek ortalama
    # cümle uzunluğu -> biraz risk
    if ind["ortalama_cumle_uzunlugu"] >= 20:
        score += 0.25
    if ind["ortalama_cumle_uzunlugu"] >= 30:
        score += 0.15
    if ind["kelime_cesitligi"] < 0.45:
        score += 0.25
    if ind["uzun_kelime_orani"] > 0.12:
        score += 0.1
    if ind["noktalama_yogunlugu"] < 0.15:
        score += 0.15
    return min(score, 0.95)


def _risk_level(p: float) -> str:
    if p < 0.33:
        return "düşük"
    if p < 0.66:
        return "orta"
    return "yüksek"


async def analyze_ai_probability(text: str) -> AIProbabilityResult:
    ind = _linguistic_indicators(text)
    heuristic = _heuristic_probability(ind)
    llm = LLMClient()

    llm_explanation = None
    llm_probability = None
    llm_error = None

    if llm.is_configured and text.strip():
        try:
            # Ölçülen dilsel göstergeleri LLM'e de ver: açıklama bu değerleri
            # yorumlayarak, tek cümlelik değil anlaşılır bir değerlendirme olsun.
            prompt = (
                "Sen akademik metnin AI tarafından yazılıp yazılmadığını inceleyen bir analizcidir. "
                "Aşağıdaki metni ve ölçülen dilsel göstergeleri birlikte değerlendir. "
                "YALNIZCA JSON döndür: "
                '{"probability": 0.0-1.0, "explanation": "4-6 cümlelik, anlaşılır Türkçe açıklama"}. '
                "Kesin tespit yapma; yalnızca risk göstergesi ver. "
                "Açıklamada şu değerleri yorumla: "
                f"kelime sayısı={ind['kelime_sayisi']}, "
                f"cümle sayısı={ind['cumle_sayisi']}, "
                f"ortalama cümle uzunluğu={ind['ortalama_cumle_uzunlugu']} kelime, "
                f"uzun kelime oranı={ind['uzun_kelime_orani']} (10+ harfli kelimelerin oranı), "
                f"kelime çeşitliliği={ind['kelime_cesitligi']} "
                "(benzersiz kelime sayısı / toplam kelime sayısı; düşük değer tekrarlı kullanım demektir), "
                f"noktalama yoğunluğu={ind['noktalama_yogunlugu']} "
                "(virgül/nokta/iki nokta gibi işaretlerin kelime başına yoğunluğu), "
                f"sezgisel olasılık={round(heuristic, 3)} "
                "(bu göstergelerden hesaplanan başlangıç tahmini). "
                "Açıklamada önce metnin genel yapısını, sonra bu göstergelerin neye işaret ettiğini, "
                "en sonunda olasılığın neden bu değere yakın olduğunu açıkla. "
                "TÜRKÇE yaz; tek cümleyle yetinme.\n\nMetin:\n" + text[:6000]
            )
            raw = await llm.chat([{"role": "user", "content": prompt}])
            import json
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            if match:
                data = json.loads(match.group())
                llm_probability = float(data.get("probability", heuristic))
                llm_probability = max(0.0, min(1.0, llm_probability))
                llm_explanation = data.get("explanation")
        except Exception as e:
            llm_error = str(e)

    if llm_probability is not None:
        probability = (llm_probability + heuristic) / 2
        explanation = llm_explanation or "LLM analizi yapıldı; açıklama bulunamadı."
        # LLM zaten göstergeleri yorumladı; ek bilgi olarak sezgisel tahmini belirt.
        explanation += f" (Sezgisel tahmin: %{heuristic*100:.0f})"
    else:
        probability = heuristic
        if not llm.is_configured:
            explanation = (
                "LLM yapılandırılmamış; yalnızca dilsel göstergeler (kelime sayısı, "
                "cümle sayısı, ortalama cümle uzunluğu, kelime çeşitliliği, "
                "uzun kelime oranı ve noktalama yoğunluğu) kullanıldı. "
                "Daha güvenilir sonuç için .env içinde LLM_BASE_URL/LLM_MODEL doldurunuz."
            )
        else:
            explanation = (
                f"LLM analizi başarısız oldu: {llm_error}. "
                "Dilsel göstergeler (kelime sayısı, cümle sayısı, ortalama cümle "
                "uzunluğu, kelime çeşitliliği, uzun kelime oranı ve noktalama "
                "yoğunluğu) kullanılarak tahmin yapıldı."
            )

    return AIProbabilityResult(
        probability=round(probability, 3),
        risk_level=_risk_level(probability),
        indicators={
            **ind,
            "sezgisel_olaslik": round(heuristic, 3),
            "llm_yapilandirilmis": llm.is_configured,
        },
        explanation=explanation,
    )
