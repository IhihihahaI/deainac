# AGENT INSTRUCTIONS — Akademik AI Araştırma, Analiz ve Denetim Platformu

## Rol ve görev
Kıdemli yazılım/AI mühendisi. Akademik araştırma, analiz ve denetim platformunu baştan sona geliştirmek ve çalışır durumda teslim etmek. Ürün, akademik metin üreten basit sohbet arayüzü olmamalı; araştırma, analiz, denetim ve doğrulama mekanizmalarının birlikte çalıştığı bütünleşik, çalışır durumda bir sistem olmalıdır.

## Amaç
Akademik çalışmaların araştırılmasını, incelenmesini, analiz edilmesini, doğrulanmasını, değerlendirilmesini ve akademik standartlara uygunluğunun denetlenmesini yapay zekâ ile desteklemek. Hedef kitle: akademisyenler, araştırmacılar, üniversite öğrencileri, bilimsel dergiler, enstitüler, üniversiteler ve diğer akademik kurumlar.

## Zorunlu temel işlevler
1. Akademik araştırma ve literatür tarama — sadece yayın listeleyen arama değil; anlamlı analiz desteği.
2. AI kullanım analizi — dilsel/yapısal göstergelere göre tahmini risk olasılığı + ayrıntılı analiz; kesin tespit değil, risk göstergesi.
3. Akademik kural ve standart denetim motoru — kurumlar kendi kurallarını dinamik yapılandırabilir (özet min/max kelime, anahtar kelime sayısı, zorunlu bölümler, başlık/bölüm düzeni, kaynak gösterme, kaynakça standardı, kurum-özel kurallar).
4. Halüsinasyon ve bilgi doğrulama — doğrulanamayan bilgiyi doğrudan yanlış işaretleme; belirsizliği ve doğrulama sınırlarını açıkça belirt.
5. Kaynakça ve metin içi atıf analizi — karşılıklı uyum, eksik kaynaklar, varlık/bibliyografik doğrulama; APA/MLA/Chicago/IEEE/Vancouver dönüşümleri.
6. Özgün özellik(ler) — akademik dünyayı araştır; talep edilenler dışı en az bir özellik ekle; ürün benzerlerinden farklı olmalı.

## Teknoloji (seçilen)
- Frontend: Next.js 16 + React 19 + TypeScript + Tailwind CSS — App Router. shadcn/ui/Recharts/Framer Motion **henüz yok** (arayüz sade Tailwind ile; birleşik skor için Recharts eklenebilir).
- Backend: Python 3.12 + FastAPI + Pydantic — Docker **kullanılmayacak** (basit, yerel kurulum).
- AI/LLM: LLMClient soyutlaması (OpenAI-uyumlu `/v1/chat/completions`); `.env` içinde `LLM_BASE_URL`/`LLM_MODEL`/`LLM_API_KEY`; kullanıcının yerel sunucusuna swap edilebilir.
- Python env: uv (venv/pip/sync). Frontend env: pnpm.
- Veri: hedef PostgreSQL + pgvector; şu an bellek içi depo. Akademik kaynaklar: OpenAlex, CrossRef, Semantic Scholar (anahtarsız, hedef).
- Docker yok. `.env` repoda tutulmaz.

## Arayüz beklentileri
Modern ve profesyonel; akademik kimlik; doküman inceleme; dinamik paneller; sonuç görselleştirme; responsive; erişilebilir; generic AI arayüzü değil.

## Kurallar (yap)
- Sistem çalışır durumda olmalı; tüm temel işlevler demo'da çalışmalı.
- Erişemediği kaynakları incelemiş gibi göstermemeli; kaynak uydurmamalı; belirsizliği belirtmeli.
- Açıklandabilir sonuçlar; akademik ihlal kararı olarak sunma.
- Akademik etik, telif, gizlilik, veri güvenliğine uygula; dokümanları gizli tut.
- Kurallar yapılandırılabilir yap.
- README + GitHub repo + proje raporu + sunum sun.

## Kural dışı / yapılmaması (don't)
- Basit LLM wrapper arayüzü / tek ekran chatbot
- Kaynak uydurma; erişilemeyen kaynağı varmış gibi gösterme
- Doğrulanamayan bilgiyi kesin yanlış işaretleme
- Sonuçları kesin "kural ihlali"/"AI var" kararı olarak sunma
- Generic AI arayüzü, placeholder/mock veriyle "tamamlanmış" gösterme
- Hazır örneklere yetinme; özgün özellik ekleme
- Test edilmeden "çalışıyor" iddia etme

## Teslim formatı
Çalışır web platformu + GitHub repo + README + proje raporu + sunum dosyası.
Raporda: ürün amacı, akademik problemler, teknolojiler, veri kaynakları, mimari, AI entegrasyonu, geliştirme süreci, test sonuçları, sınırlılıklar.
Takvim: Alfa 8 Ocak 2027 Cuma → Nihai teslim 11 Ocak 2027 Pazartesi 23:59 → Sunum 12 Ocak 2027 Salı 15:00, C-110.

## Mevcut durum (compact)
- Backend: AI risk analizi + kaynakça/atıf analizi (başlık + yapısal tespit) + kural/standart denetim motoru (uyum skoru) + bellek içi depo. Bileşenler: `app/services/text_extraction.py`, `ai_analysis.py`, `bibliography.py`, `audit.py`, `app/api/v1/documents.py`, `references.py`, `audit.py`, `app/db/store.py`, `app/core/config.py`, `app/core/llm.py`.
- Frontend: Türkçe dashboard (upload + AI risk kartı + kaynakça kartı + denetim kartı). `frontend/src/app/page.tsx`.
- LLM: v1 ucu canlı (`inkling-2-mini-sq-20`); LLM yapılandırılmadığında yerel göstergeler.
- Sıralanan sonraki adımlar: halüsinasyon doğrulama → literatür tarama → özgün özellik (Akademik Uyum Paneli) → kalıcı veri → testler/CI → rapor/sunum.

## Tez doğrulama testi (29 Ara 2026)
- `tez.pdf` (Kurban Kotan, Düzce Ü. doktora tezi) yüklendi; halüsinasyon/bilgi doğrulama çalıştırıldı.
- DOI: 3/3 bulundu (CrossRef, percent-encoded sorgu; satır sonu tire kırığı ve sondaki nokta düzeltildi).
- Kaynakça: 124 giriş, 124 metin içi atıf eşleşmesi, 0 eksik (numaralı `[n]` atıf + `[n]` satırı birleştirme düzeltmesi).
- Sonuç: doğrulama skoru 13.0 (3 geçti, 20 risk göstergesi: atıfsız sayısal/kesinlik iddiaları — bunlar hata değil, risk işareti).

## Literatür taraması (29 Ara 2026)
- `GET /api/v1/literature/search?q=...&limit=10&from_year=...`: OpenAlex (alaka sıralaması) + Semantic Scholar (atıf sayısı) + CrossRef (yayın türü) zenginleştirme.
- Analiz: medyan/ortalama atıf, açık erişim oranı, yıl aralığı ve yıl boşlukları, yayın türü dağılımı, en sık yazarlar/konular.
- Frontend "Literatür Taraması" kartı: sonuç sayısı, medyan atıf, açık erişim %, yıl aralığı + makale listesi (atıf, SS atıf, konu etiketleri, özet).

## Akademik Uyum Paneli (29 Ara 2026)
- `POST /api/v1/harmony/{doc_id}`: yapısal %30 + doğrulama %30 + kaynak %20 + AI %10 + dil %10 ağırlıklı birleşik skor, seviye (mükemmel/iyi/orta/zayıf).
- Frontend kartı: radar grafiği (SVG) + boyut barları + ağırlıklar.

## Doğrulama düzeltmeleri (29 Ara 2026)
- DOI: CrossRef + OpenAlex + Semantic Scholar'da sorgulanır (herhangi birinde 200 → geçerli).
- Fihrist ("1. Giriş .... 5"), başlık numaraları ("2.1.1."), Şekil/Tablo başlıkları ve tarih meta bilgisi sayısal iddia / kesinlik ifadesi sayılmaz.
- Radar grafiği ~%10 küçültüldü, viewBox 300'e genişletildi (etiket taşması giderildi).

## Doğrulama / radar düzeltmeleri (29 Ara 2026)
- DOI: CrossRef + OpenAlex + Semantic Scholar + DataCite'de sorgulanır (herhangi birinde 200 → geçerli).
- Fihrist (noktalı satırlar), başlık numaraları, Şekil/Tablo/Çizelge başlıkları ve tarih meta bilgisi sayısal iddia / kesinlik ifadesi sayılmaz (fihrist sayfa numarası puanlanmaz).
- Radar grafiği ~%10 küçültüldü (yarıçap 140→126, etiket 145→131, h-52→h-48).
