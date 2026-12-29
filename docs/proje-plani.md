# Akademik AI Araştırma, Analiz ve Denetim Platformu — Proje Planı

## Proje özeti
Akademik çalışmaların araştırılmasını, incelenmesini, analiz edilmesini, doğrulanmasını, değerlendirilmesini ve akademik standartlara uygunluğunun denetlenmesini yapay zekâ ile destekleyen platform. Sadece metin üreten chatbot değil; araştırma, analiz, denetim ve doğrulama mekanizmalarının birlikte çalıştığı bütünleşik, çalışır durumda bir sistem.

Hedef kitle: akademisyenler, araştırmacılar, öğrenciler, bilimsel dergiler, enstitüler, üniversiteler.

## Zorunlu temel işlevler
1. Akademik araştırma ve literatür tarama — anlamlı analiz desteği (sadece yayın listeleme değil).
2. AI kullanım analizi — dilsel/yapısal göstergelere göre tahmini risk olasılığı + detaylı analiz; kesin tespit değil, risk göstergesi.
3. Akademik kural ve standart denetim motoru — kurumlar kendi kurallarını dinamik yapılandırabilir (özet min/max kelime, anahtar kelime sayısı, zorunlu bölümler, başlık/bölüm düzeni, kaynak gösterme, kaynakça standartları, kurum-özel kurallar).
4. Halüsinasyon ve bilgi doğrulama — doğrulanamayan bilgiyi yanlış işaretleme; belirsizliği ve doğrulama sınırlarını açıkça belirt.
5. Kaynakça ve metin içi atıf analizi — karşılıklı uyum, eksik kaynaklar, varlık/bibliyografik doğrulama; APA/MLA/Chicago/IEEE/Vancouver dönüşümleri.
6. Özgün özellik — akademik dünyayı araştır; talep edilenler dışı en az bir özellik ekle.

## Kural dışı (don't)
- Basit LLM wrapper arayüzü / tek ekran chatbot
- Kaynak uydurma; erişilemeyen kaynağı varmış gibi gösterme
- Doğrulanamayan bilgiyi kesin yanlış işaretleme
- Sonuçları kesin "kural ihlali" / "AI var" kararı olarak sunma
- Generic AI arayüzü, placeholder/mock veriyle "tamamlanmış" gösterme
- Hazır örneklere yetinme; özgün özellik ekleme
- Test edilmeden "çalışıyor" iddia etme

## Teslim formatı
- Çalışır web platformu + GitHub repo + README (kurulum/kullanım) + proje raporu + sunum dosyası
- Raporda: ürün amacı, akademik problemler, teknolojiler, veri kaynakları, mimari, AI entegrasyonu, geliştirme süreci, test sonuçları, sınırlılıklar
- Takvim: Alfa 8 Ocak 2027 Cuma → Nihai teslim 11 Ocak 2027 Pazartesi 23:59 → Sunum 12 Ocak 2027 Salı 15:00 (C-110)

## Teknoloji seçimi (onaylandı)
- Frontend: Next.js 15 (App Router) + React + TypeScript + Tailwind + shadcn/ui + Recharts
- Backend: Python + FastAPI + Pydantic — /api/v1 REST + SSE (canlı ilerleme)
- Veritabanı: Docker YOK; devde SQLite (zero-config), şema PostgreSQL/pgvector'a taşınabilir şekilde (sqlalchemy model + DATABASE_URL ile geçiş)
- Python env: uv ile (uv venv + uv pip install / uv sync); uv python install ile 3.12 önerilir (3.14'le bazı NLP kütüphaneleri uyumsuz olabilir)
- Frontend env: pnpm (Node 26 mevcut)
- Akademik kaynaklar: OpenAlex / CrossRef / Semantic Scholar (ücretsiz uç noktalar, anahtarsız)
- AI/LLM: LLMClient soyutlaması; ilk sürümde kullanıcının v1 ucundan erişim (OpenAI-uyumlu /v1/chat/completions formatı varsayımı: base_url + api_key + model, .env ile). Sonradan kullanıcının lokal sunucusuna swap edilecek.
- Docker: kullanılmayacak; docker-compose opsiyonel gelebilir.

## Klasör yapısı (öneri)
```
akademik-platform/
├── frontend/            # Next.js app
│   ├── app/             # dashboard, analiz, kaynakça, rapor
│   ├── components/ui/   # shadcn/ui
│   └── lib/
├── backend/
│   ├── pyproject.toml   # uv
│   └── app/
│       ├── main.py
│       ├── api/v1/      # routes: documents, analysis, references, rules
│       ├── core/        # config, llm client, deps
│       ├── services/    # text_extraction, ai_analysis, rules_engine, bibliography, validation
│       ├── models/      # pydantic schemas
│       └── db/          # sqlalchemy models
└── docs/                # proje raporu, sunum
```

## Veri modeli (ilk sürüm)
- Document (id, title, author, file_path, content_text, status, created_at)
- Analysis (document_id, tipo, result_json, created_at) — tipler: ai_probability, rules, references, validation
- RuleSet / Rule (kurum özel kurallar: min/max özet kelime, anahtar kelime, zorunlu bölümler, başlık/düzen, kaynakça standardı)
- Reference (document_id, bib_entry, doi, source, style, in_text_present)
- Project (kurum/çalışma grubu kapsamı)

## API sözleşmesi (v1)
- POST /api/v1/documents — yükle (PDF/DOCX/TXT), metin çıkar
- POST /api/v1/analysis/ai-probability — AI risk analizi → skor + detaylar
- POST /api/v1/analysis/rules — kurallara göre denetim → ihlal listesi
- POST /api/v1/analysis/references — kaynakça/atıf karşılıklı uyum
- POST /api/v1/analysis/validation — bilgi doğrulama (LLM + kaynak varlık kontrolü)
- GET /api/v1/projects/{id}/report — birleşik rapor

## Özgün özellik (öneri)
"Akademik Uyum Paneli" — AI risk + kural uyumu + kaynakça uyumu + doğrulama sonuçlarını tek skor ve radar grafikte toplayan, rapora dönüştürülebilir dashboard. Akademik ihlal kararı vermez, risk göstergesi olarak sunar.

## İlk sürüm (iskelet + tek modül)
1. Monorepo iskeleti: frontend/ + backend/ (uv) + .env.example + README iskelesi
2. İskelet + tek modül: PDF/DOCX/TXT yükleme → metin çıkarma → AI risk analizi (dilsel/yapısal + LLM v1 ucu) → dashboard'da skor + detay
3. Sonraki adımlar: kaynakça analizi → kural denetimi → validation → literatür tarama → birleşik rapor + sunum

## Sonraki adımlar (ilk sürüm sonrası plan)
- Kaynakça analizi (APA/MLA/Chicago/IEEE/Vancouver dönüşümleri)
- Kural denetim motoru (yapılandırılabilir kurallar)
- Halüsinasyon/bilgi doğrulama (LLM + kaynak varlık kontrolü)
- Literatür tarama (OpenAlex/CrossRef/Semantic Scholar)
- Özgün özellik: Akademik Uyum Paneli
- Testler (backend + frontend), CI/CD, GitHub repo
- Proje raporu + sunum dosyası
