# Akademik Yapay Zekâ Destekli Araştırma, Analiz ve Denetim Platformu

Akademik çalışmaların araştırılmasını, incelenmesini, analiz edilmesini, doğrulanmasını, değerlendirilmesini ve akademik standartlara uygunluğunun denetlenmesini yapay zekâ ile destekleyen platform. Sadece metin üretmek yerine araştırma, analiz, denetim ve doğrulama mekanizmalarını birleştiren bir araştırma-denetim motoru.

**Hedef kitle:** akademisyenler, araştırmacılar, üniversite öğrencileri, bilimsel dergiler, enstitüler, üniversiteler ve diğer akademik kurumlar.

## Teslim
Çalışır web platformu + repo + README (kurulum/kullanım) + proje raporu + sunum dosyası.

**Takvim:** Alfa 8 Ocak 2027 Cuma → Nihai teslim 11 Ocak 2027 Pazartesi 23:59 → Sunum 12 Ocak 2027 Salı 15:00 (C-110).

## Teknoloji (seçilen)
- **Frontend:** Next.js 16 (React 19) + TypeScript + Tailwind CSS — App Router, `src/app/`
- **Backend:** Python 3.12 + FastAPI + Pydantic
- **AI/LLM:** LLMClient (OpenAI-uyumlu v1 ucu) — `.env` içinde `LLM_BASE_URL`/`LLM_MODEL`/`LLM_API_KEY`; kullanıcının yerel sunucusuna swap edilebilir
- **Python env:** uv (`uv venv`, `uv pip install -e .`) — Docker kullanılmıyor
- **Frontend env:** pnpm
- **Veri (hedef):** PostgreSQL + pgvector; şu an bellek içi depo (`backend/app/db/store.py`)
- **Akademik kaynaklar (hedef):** OpenAlex, CrossRef, Semantic Scholar (anahtarsız)
- Docker yok; `.env` dosyaları repoya dahil edilmez (.gitignore)

## Mimari özet
```
frontend/src/app/page.tsx  →  (belge yükleme + analiz kartları)
backend/app/
├── core/config.py        (pydantic-settings .env okuma)
├── core/llm.py            (OpenAI-uyumlu v1 istemcisi)
├── services/text_extraction.py  (PDF/DOCX/TXT/MD çıkarımı)
├── services/ai_analysis.py      (dilsel göstergeler + LLM risk analizi)
├── services/bibliography.py     (kaynakça/atıf analizi — başlık + yapısal tespit)
├── services/audit.py            (kural/standart denetim motoru)
├── api/v1/documents.py    (yükle, getir, AI risk analizi)
├── api/v1/references.py   (kaynakça analizi)
├── api/v1/audit.py        (kural denetimi)
└── db/store.py            (bellek içi depo)
```

## API (v1)
- `GET /api/v1/health`
- `POST /api/v1/documents` — PDF/DOCX/TXT/MD yükle, metin çıkar
- `GET /api/v1/documents/{doc_id}`
- `POST /api/v1/analysis/ai-probability/{doc_id}` — AI risk analizi (skor + göstergeler + açıklama)
- `POST /api/v1/references/analyze/{doc_id}` — kaynakça/atıf karşılıklı uyum
- `POST /api/v1/audit/{doc_id}` — kural/standart denetimi (JSON profil isteğe bağlı)

## Yapılan (şu ana kadar)
- Backend iskelet + AI risk analizi (dilsel göstergeler + LLM; canlı test edildi)
- Frontend dashboard (belge yükleme → AI risk analizi → kaynakça/atıf analizi kartları)
- Kaynakça analizi: başlık tespiti (başlıklı veya numaralı) + **yapısal tespit** (başlık yoksa yıl/yazar/DOI yapısından ayırma), karşılıklı uyum, stil tespiti, `section_source` (başlık/yapı/yok) notu
- Kural/standart denetim motoru: yapılandırılabilir profil (varsayılan: özet 100–300 kelime, 3–8 anahtar kelime, zorunlu bölümler, başlık düzeni, kaynakça standardı, uyum skoru)
- `.env` ile v1 ucu canlı: model `inkling-2-mini-sq-20` çalışıyor; LLM yapılandırılmadığında yerel göstergelerle çalışıyor
- `.gitignore`, README, docs/proje-plani.md, docs/ornek.txt, docs/ornek_kaynakca.txt

## Yapılacak (sırada)
1. Halüsinasyon/bilgi doğrulama (LLM + kaynak varlık kontrolü; doğrulanamayan bilgiyi yanlış işaretleme)
2. Literatür tarama (OpenAlex/CrossRef/Semantic Scholar; anlamlı analiz desteği)
3. Özgün özellik: "Akademik Uyum Paneli" (AI risk + kural + kaynakça + doğrulama birleşik skor + radar grafiği)
4. Kalıcı veri modeli (bellek içi depo → SQLite/PostgreSQL)
5. Testler + CI + GitHub repo
6. Proje raporu + sunum (raporda: ürün amacı, akademik problemler, teknolojiler, veri kaynakları, mimari, AI entegrasyonu, geliştirme süreci, test sonuçları, sınırlılıklar)

## Kurulum
```bash
# Backend
cd backend
cp .env.example .env   # LLM bilgilerini doldurun (.env repoya dahil edilmez)
uv venv --python 3.12
uv pip install -e .
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000

# Frontend
cd frontend
cp .env.local.example .env.local
pnpm install
pnpm dev
```
- Backend: http://127.0.0.1:8000/api/v1/health
- Frontend: http://127.0.0.1:3000

## Kurallar / dikkatler
- Sonuçlar **risk göstergesidir**; kesin "AI var"/"kural ihlali" kararı değildir (ekranda da belirtilir)
- Kaynak uydurma; erişilemeyen kaynak varmış gibi sunma; belirsizliği açık belirt
- Test edilmeden "çalışıyor" iddia etme
- Doc'ler gizli kalır (doküman içerikleri repoda tutulmaz)

## Tez doğrulama örneği
`tez.pdf` üzerinde halüsinasyon/bilgi doğrulama: 3/3 DOI CrossRef'te bulundu; kaynakça 124 giriş ve 124 metin içi atıf tam eşleşti (0 eksik). Detay: `POST /api/v1/validation/{doc_id}`.

## Literatür taraması
`GET /api/v1/literature/search?q=...` — OpenAlex + Semantic Scholar + CrossRef: atıf, açık erişim ve konu analizi. Frontend "Literatür Taraması" kartında sonuçlar ve medyan atıf gösterilir.
