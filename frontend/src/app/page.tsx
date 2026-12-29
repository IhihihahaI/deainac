"use client";

import { useState, useRef } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000";

type AnalysisResult = {
  probability: number;
  risk_level: string;
  indicators: Record<string, number | boolean>;
  explanation: string;
  note: string;
};

export default function Dashboard() {
  const [file, setFile] = useState<File | null>(null);
  const [docId, setDocId] = useState<string | null>(null);
  const [status, setStatus] = useState<"idle" | "uploading" | "analyzing" | "done" | "error">("idle");
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [uploadInfo, setUploadInfo] = useState<{ title: string; word_count: number } | null>(null);
  const [refsResult, setRefsResult] = useState<any>(null);
  const [refsStatus, setRefsStatus] = useState<"idle" | "running" | "done" | "error">("idle");
  const [refsError, setRefsError] = useState<string | null>(null);
  const [auditResult, setAuditResult] = useState<any>(null);
  const [auditStatus, setAuditStatus] = useState<"idle" | "running" | "done" | "error">("idle");
  const [auditError, setAuditError] = useState<string | null>(null);
  const [validationResult, setValidationResult] = useState<any>(null);
  const [validationStatus, setValidationStatus] = useState<"idle" | "running" | "done" | "error">("idle");
  const [validationError, setValidationError] = useState<string | null>(null);
  const [litQuery, setLitQuery] = useState("missing data imputation");
  const [litResult, setLitResult] = useState<any>(null);
  const [litStatus, setLitStatus] = useState<"idle" | "running" | "done" | "error">("idle");
  const [litError, setLitError] = useState<string | null>(null);
  const [harmonyResult, setHarmonyResult] = useState<any>(null);
  const [harmonyStatus, setHarmonyStatus] = useState<"idle" | "running" | "done" | "error">("idle");
  const [harmonyError, setHarmonyError] = useState<string | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);

  async function handleUpload() {
    if (!file) {
      setError("Önce bir dosya seçin (PDF, DOCX, TXT veya MD).");
      setStatus("error");
      return;
    }
    setStatus("uploading");
    setError(null);
    setResult(null);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API_BASE}/api/v1/documents`, { method: "POST", body: form });
      if (!res.ok) {
        const txt = await res.text();
        throw new Error(`Yükleme başarısız (${res.status}): ${txt}`);
      }
      const doc = await res.json();
      setDocId(doc.id);
      setUploadInfo({ title: doc.title, word_count: doc.word_count });

      setStatus("analyzing");
      const res2 = await fetch(`${API_BASE}/api/v1/analysis/ai-probability/${doc.id}`, { method: "POST" });
      if (!res2.ok) {
        const txt = await res2.text();
        throw new Error(`Analiz başarısız (${res2.status}): ${txt}`);
      }
      const data: AnalysisResult = await res2.json();
      setResult(data);
      setStatus("done");
    } catch (e: any) {
      setError(e?.message ?? "Bilinmeyen hata");
      setStatus("error");
    }
  }

  async function handleReferences() {
    if (!docId) {
      setRefsError("Önce bir belge yükleyin.");
      setRefsStatus("error");
      return;
    }
    setRefsStatus("running");
    setRefsError(null);
    setRefsResult(null);
    try {
      const res = await fetch(`${API_BASE}/api/v1/references/analyze/${docId}`, { method: "POST" });
      if (!res.ok) throw new Error(`Kaynakça analizi başarısız (${res.status})`);
      const data = await res.json();
      setRefsResult(data);
      setRefsStatus("done");
    } catch (e: any) {
      setRefsError(e?.message ?? "Bilinmeyen hata");
      setRefsStatus("error");
    }
  }

  async function handleAudit() {
    if (!docId) {
      setAuditError("Önce bir belge yükleyin.");
      setAuditStatus("error");
      return;
    }
    setAuditStatus("running");
    setAuditError(null);
    setAuditResult(null);
    try {
      const res = await fetch(`${API_BASE}/api/v1/audit/${docId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
      if (!res.ok) throw new Error(`Denetim başarısız (${res.status})`);
      const data = await res.json();
      setAuditResult(data);
      setAuditStatus("done");
    } catch (e: any) {
      setAuditError(e?.message ?? "Bilinmeyen hata");
      setAuditStatus("error");
    }
  }

  async function handleHarmony() {
    if (!docId) {
      setHarmonyError("Önce bir belge yükleyin.");
      setHarmonyStatus("error");
      return;
    }
    setHarmonyStatus("running");
    setHarmonyError(null);
    setHarmonyResult(null);
    try {
      const res = await fetch(`${API_BASE}/api/v1/harmony/${docId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({}),
      });
      if (!res.ok) throw new Error(`Panel başarısız (${res.status})`);
      setHarmonyResult(await res.json());
      setHarmonyStatus("done");
    } catch (e: any) {
      setHarmonyError(e?.message ?? "Bilinmeyen hata");
      setHarmonyStatus("error");
    }
  }

  async function handleLiterature() {
    if (!litQuery.trim()) {
      setLitError("Bir arama konusu girin.");
      setLitStatus("error");
      return;
    }
    setLitStatus("running");
    setLitError(null);
    setLitResult(null);
    try {
      const res = await fetch(`${API_BASE}/api/v1/literature/search?q=${encodeURIComponent(litQuery.trim())}&limit=10`, {
        method: "GET",
      });
      if (!res.ok) throw new Error(`Literatür araması başarısız (${res.status})`);
      setLitResult(await res.json());
      setLitStatus("done");
    } catch (e: any) {
      setLitError(e?.message ?? "Bilinmeyen hata");
      setLitStatus("error");
    }
  }

  async function handleValidation() {
    if (!docId) {
      setValidationError("Önce bir belge yükleyin.");
      setValidationStatus("error");
      return;
    }
    setValidationStatus("running");
    setValidationError(null);
    setValidationResult(null);
    try {
      const res = await fetch(`${API_BASE}/api/v1/validation/${docId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ use_llm: true, verify_dois: true, verify_urls: true }),
      });
      if (!res.ok) throw new Error(`Doğrulama başarısız (${res.status})`);
      const data = await res.json();
      setValidationResult(data);
      setValidationStatus("done");
    } catch (e: any) {
      setValidationError(e?.message ?? "Bilinmeyen hata");
      setValidationStatus("error");
    }
  }

  const riskColor =
    result?.risk_level === "yüksek"
      ? "text-red-600"
      : result?.risk_level === "orta"
        ? "text-amber-600"
        : "text-emerald-600";

  return (
    <main className="min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <header className="border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
        <div className="mx-auto max-w-5xl px-6 py-6">
          <h1 className="text-2xl font-bold tracking-tight">Akademik AI Araştırma &amp; Denetim Platformu</h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Akademik araştırma, analiz ve denetim motoru — v1
          </p>
        </div>
      </header>

      <section className="mx-auto max-w-5xl px-6 py-10">
        <div className="grid gap-6 md:grid-cols-2">
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <h2 className="text-lg font-semibold">Belge yükle</h2>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              PDF, DOCX veya düz metin (.txt/.md) yükleyin.
            </p>
            <div className="mt-4 flex flex-col gap-3">
              <input
                ref={fileInput}
                type="file"
                accept=".pdf,.docx,.txt,.md,.markdown"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                className="block w-full rounded-lg border border-slate-300 p-2 text-sm dark:border-slate-700"
              />
              {file && (
                <div className="text-xs text-emerald-700 dark:text-emerald-400">
                  Seçilen: {file.name} ({(file.size / 1024).toFixed(1)} KB)
                </div>
              )}
              <button
                onClick={handleUpload}
                disabled={status === "uploading" || status === "analyzing"}
                className="rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-50"
              >
                {status === "uploading"
                  ? "Yükleniyor…"
                  : status === "analyzing"
                    ? "Analiz ediliyor…"
                    : "Yükle ve analiz et"}
              </button>
            </div>

            {uploadInfo && (
              <div className="mt-4 rounded-lg bg-slate-50 p-3 text-sm dark:bg-slate-800">
                <div className="font-medium">{uploadInfo.title}</div>
                <div className="text-slate-500 dark:text-slate-400">
                  {uploadInfo.word_count} kelime · {docId}
                </div>
              </div>
            )}
            {error && (
              <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700 dark:bg-red-950 dark:text-red-300">
                {error}
              </div>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <h2 className="text-lg font-semibold">AI Kullanım Analizi</h2>
            {!result && status !== "analyzing" && (
              <p className="mt-3 text-sm text-slate-500 dark:text-slate-400">
                Bir belge yükleyip analiz edildiğinde sonuç burada gösterilir.
              </p>
            )}
            {status === "analyzing" && (
              <p className="mt-3 text-sm text-indigo-600 dark:text-indigo-400">Analiz yapılıyor…</p>
            )}
            {result && (
              <div className="mt-4">
                <div className="flex items-baseline gap-3">
                  <span className="text-5xl font-bold tabular-nums">{(result.probability * 100).toFixed(0)}%</span>
                  <span className={`text-lg font-semibold ${riskColor}`}>· {result.risk_level} risk</span>
                </div>
                <p className="mt-3 text-sm text-slate-600 dark:text-slate-300">{result.explanation}</p>
                <p className="mt-2 text-xs italic text-slate-400 dark:text-slate-500">{result.note}</p>

                <h3 className="mt-4 text-sm font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                  Göstergeler
                </h3>
                <dl className="mt-2 grid grid-cols-2 gap-2 text-sm">
                  {Object.entries(result.indicators).map(([k, v]) => (
                    <div key={k} className="flex justify-between border-b border-slate-100 py-1 dark:border-slate-800">
                      <dt className="text-slate-500 dark:text-slate-400">
                        {({
                          kelime_sayisi: "Kelime sayısı",
                          cumle_sayisi: "Cümle sayısı",
                          ortalama_cumle_uzunlugu: "Ortalama cümle uzunluğu",
                          uzun_kelime_orani: "Uzun kelime oranı",
                          kelime_cesitligi: "Kelime çeşitliliği",
                          noktalama_yogunlugu: "Noktalama yoğunluğu",
                          sezgisel_olaslik: "Sezgisel olasılık",
                          llm_yapilandirilmis: "LLM yapılandırılmış mı",
                        } as Record<string, string>)[k] ?? k}
                      </dt>
                      <dd className="font-medium tabular-nums">{typeof v === "boolean" ? (v ? "evet" : "hayır") : v}</dd>
                    </div>
                  ))}
                </dl>
              </div>
            )}
          </div>
        </div>

        <div className="mt-6 rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold">Kaynakça ve Atıf Analizi</h2>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                Kaynakça bölümü, metin içi atıflar ve karşılıklı uyum (aday tespit).
              </p>
            </div>
            <button
              onClick={handleReferences}
              disabled={refsStatus === "running" || !docId}
              className="rounded-lg bg-teal-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-teal-700 disabled:opacity-50"
            >
              {refsStatus === "running" ? "Analiz ediliyor…" : "Kaynakça analiz et"}
            </button>
          </div>

          {refsError && (
            <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700 dark:bg-red-950 dark:text-red-300">{refsError}</div>
          )}

          {refsResult && (
            <div className="mt-4">
              <div className="grid gap-2 text-sm sm:grid-cols-3">
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                  <div className="text-2xl font-bold tabular-nums">{refsResult.reference_count}</div>
                  <div className="text-slate-500 dark:text-slate-400">Kaynakça girişi</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                  <div className="text-2xl font-bold tabular-nums">{refsResult.in_text_citation_count}</div>
                  <div className="text-slate-500 dark:text-slate-400">Metin içi atıf</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                  <div className="text-2xl font-bold tabular-nums">{refsResult.matched_count}</div>
                  <div className="text-slate-500 dark:text-slate-400">Eşleşen atıf</div>
                </div>
              </div>
              <div className="mt-3 text-sm">
                <span className="font-medium text-slate-500 dark:text-slate-400">Tespit edilen stil: </span>
                <span className="font-semibold">{refsResult.style}</span>
                <span className="ml-2 rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                  bölüm kaynağı: {refsResult.section_source}
                </span>
              </div>

              {refsResult.in_text_without_bibliography?.length > 0 && (
                <div className="mt-3 rounded-lg bg-amber-50 p-3 text-sm text-amber-800 dark:bg-amber-950 dark:text-amber-300">
                  <div className="font-semibold">Atıf var, kaynakça yok</div>
                  <ul className="mt-1 list-inside list-disc">
                    {refsResult.in_text_without_bibliography.map((r: string, i: number) => <li key={i}>{r}</li>)}
                  </ul>
                </div>
              )}
              {refsResult.bibliography_without_text?.length > 0 && (
                <div className="mt-3 rounded-lg bg-amber-50 p-3 text-sm text-amber-800 dark:bg-amber-950 dark:text-amber-300">
                  <div className="font-semibold">Kaynakçada var, metinde atıf yok</div>
                  <ul className="mt-1 list-inside list-disc">
                    {refsResult.bibliography_without_text.map((r: string, i: number) => <li key={i}>{r}</li>)}
                  </ul>
                </div>
              )}
              {refsResult.references?.length > 0 && (
                <details className="mt-3 rounded-lg border border-slate-200 p-3 text-sm dark:border-slate-700">
                  <summary className="cursor-pointer font-medium">Kaynakça listesi ({refsResult.references.length})</summary>
                  <ul className="mt-2 space-y-1 text-xs text-slate-600 dark:text-slate-300">
                    {refsResult.references.map((r: any, i: number) => <li key={i}>{r.raw}</li>)}
                  </ul>
                </details>
              )}
              <ul className="mt-3 space-y-1 text-xs text-slate-400 dark:text-slate-500">
                {refsResult.notes?.map((n: string, i: number) => <li key={i}>• {n}</li>)}
              </ul>
            </div>
          )}
        </div>

        <div className="mt-6 rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold">Kural ve Standart Denetimi</h2>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                Özet/anahtar kelime sınırları, zorunlu bölümler, başlık düzeni ve kaynakça standardı.
              </p>
            </div>
            <button
              onClick={handleAudit}
              disabled={auditStatus === "running" || !docId}
              className="rounded-lg bg-violet-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-violet-700 disabled:opacity-50"
            >
              {auditStatus === "running" ? "Denetleniyor…" : "Denetle"}
            </button>
          </div>

          {auditError && (
            <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700 dark:bg-red-950 dark:text-red-300">{auditError}</div>
          )}

          {auditResult && (
            <div className="mt-4">
              <div className="grid gap-2 text-sm sm:grid-cols-3">
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                  <div className="text-2xl font-bold tabular-nums">{auditResult.compliance_score}%</div>
                  <div className="text-slate-500 dark:text-slate-400">Uyum skoru</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                  <div className="text-2xl font-bold tabular-nums">{auditResult.passed_count}</div>
                  <div className="text-slate-500 dark:text-slate-400">Geçen kural</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                  <div className="text-2xl font-bold tabular-nums">{auditResult.failed_count}</div>
                  <div className="text-slate-500 dark:text-slate-400">İhlal / eksik</div>
                </div>
              </div>
              <div className="mt-3 text-sm">
                <span className="font-medium text-slate-500 dark:text-slate-400">Tespit edilen başlıklar: </span>
                <span className="font-semibold">{auditResult.headings?.join(" → ")}</span>
              </div>
              <ul className="mt-3 space-y-2 text-sm">
                {auditResult.checks?.map((c: any, i: number) => (
                  <li key={i} className={`rounded-lg border p-3 ${c.passed ? "border-emerald-200 bg-emerald-50 dark:border-emerald-800 dark:bg-emerald-950" : "border-amber-200 bg-amber-50 dark:border-amber-800 dark:bg-amber-950"}`}>
                    <span className="font-semibold">{c.passed ? "✓" : "✗"} {c.title}</span>
                    <span className="ml-2 text-slate-600 dark:text-slate-300">({c.severity}) {c.message}</span>
                  </li>
                ))}
              </ul>
              <ul className="mt-3 space-y-1 text-xs text-slate-400 dark:text-slate-500">
                {auditResult.notes?.map((n: string, i: number) => <li key={i}>• {n}</li>)}
              </ul>
            </div>
          )}
        </div>

        <div className="mt-6 rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold">Halüsinasyon ve Bilgi Doğrulama</h2>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                DOI/URL varlığı, atıf uyumu, sayısal ve kesinlik iddiaları, LLM şüphe listesi.
              </p>
            </div>
            <button
              onClick={handleValidation}
              disabled={validationStatus === "running" || !docId}
              className="rounded-lg bg-orange-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-orange-700 disabled:opacity-50"
            >
              {validationStatus === "running" ? "Doğrulanıyor…" : "Doğrula"}
            </button>
          </div>

          {validationError && (
            <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700 dark:bg-red-950 dark:text-red-300">{validationError}</div>
          )}

          {validationResult && (
            <div className="mt-4">
              <div className="grid gap-2 text-sm sm:grid-cols-3">
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                  <div className="text-2xl font-bold tabular-nums">{validationResult.verification_score}%</div>
                  <div className="text-slate-500 dark:text-slate-400">Doğrulama skoru</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                  <div className="text-2xl font-bold tabular-nums">{validationResult.passed_count}</div>
                  <div className="text-slate-500 dark:text-slate-400">Doğrulanan</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                  <div className="text-2xl font-bold tabular-nums">{validationResult.failed_count}</div>
                  <div className="text-slate-500 dark:text-slate-400">Şüpheli / eksik</div>
                </div>
              </div>
              <div className="mt-3 text-sm">
                <span className="font-medium text-slate-500 dark:text-slate-400">LLM kullanıldı: </span>
                <span className="font-semibold">{validationResult.llm_used ? "evet" : "hayır"}</span>
                {validationResult.llm_error && <span className="ml-2 text-xs text-slate-400">({validationResult.llm_error})</span>}
              </div>
              <ul className="mt-3 space-y-2 text-sm">
                {validationResult.checks?.map((c: any, i: number) => (
                  <li key={i} className={`rounded-lg border p-3 ${c.passed ? "border-emerald-200 bg-emerald-50 dark:border-emerald-800 dark:bg-emerald-950" : "border-amber-200 bg-amber-50 dark:border-amber-800 dark:bg-amber-950"}`}>
                    <span className="font-semibold">{c.passed ? "✓" : "✗"}</span>
                    <span className="ml-2 text-slate-600 dark:text-slate-300">{c.message}</span>
                  </li>
                ))}
              </ul>
              <ul className="mt-3 space-y-1 text-xs text-slate-400 dark:text-slate-500">
                {validationResult.notes?.map((n: string, i: number) => <li key={i}>• {n}</li>)}
              </ul>
            </div>
          )}
        </div>


        <div className="mt-6 rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold">Akademik Uyum Paneli</h2>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                Yapısal, doğrulama, kaynak, AI ve dil uyumunu tek birleşik skorla birleştirir.
              </p>
            </div>
            <button
              onClick={handleHarmony}
              disabled={harmonyStatus === "running" || !docId}
              className="rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-700 disabled:opacity-50"
            >
              {harmonyStatus === "running" ? "Hesaplanıyor…" : "Paneli hesapla"}
            </button>
          </div>
          {harmonyError && (
            <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700 dark:bg-red-950 dark:text-red-300">{harmonyError}</div>
          )}
          {harmonyResult && (() => {
            const dims = harmonyResult.dimensions ?? [];
            const pts = dims.map((d: any, i: number) => {
              const ang = -Math.PI / 2 + (i * 2 * Math.PI) / dims.length;
              const r = 70 + (d.score / 100) * 70;
              return `${120 + r * Math.cos(ang)},${120 + r * Math.sin(ang)}`;
            }).join(" ");
            return (
              <div className="mt-4">
                <div className="flex flex-wrap items-center gap-4">
                  <svg viewBox="0 0 240 240" className="h-56 w-56 shrink-0">
                    {[0.33, 0.66, 1].map((s) => (
                      <polygon key={s} points={dims.map((_d: any, i: number) => {
                        const ang = -Math.PI / 2 + (i * 2 * Math.PI) / dims.length;
                        const r = 140 * s;
                        return `${120 + r * Math.cos(ang)},${120 + r * Math.sin(ang)}`;
                      }).join(" ")} fill="none" stroke="#94a3b8" strokeWidth="1" />
                    ))}
                    <polygon points={pts} fill="rgba(16,185,129,0.35)" stroke="#10b981" strokeWidth="2" />
                    {dims.map((d: any, i: number) => {
                      const ang = -Math.PI / 2 + (i * 2 * Math.PI) / dims.length;
                      return <text key={i} x={120 + 158 * Math.cos(ang)} y={120 + 158 * Math.sin(ang)} textAnchor="middle" dominantBaseline="middle" className="fill-slate-500 dark:fill-slate-400" fontSize="11">{d.label}</text>;
                    })}
                  </svg>
                  <div>
                    <div className="text-5xl font-bold tabular-nums">{harmonyResult.overall_score}%</div>
                    <div className="mt-1 text-sm text-slate-500 dark:text-slate-400">Birleşik Akademik Uyum Skoru · {harmonyResult.level}</div>
                    <div className="mt-2 text-sm text-slate-500 dark:text-slate-400">Kelime: {harmonyResult.word_count} · Denetim: {harmonyResult.audit_compliance_score}% · Doğrulama: {harmonyResult.validation_verification_score}%</div>
                  </div>
                </div>
                <div className="mt-3 space-y-2">
                  {dims.map((d: any) => (
                    <div key={d.key}>
                      <div className="flex justify-between text-sm"><span>{d.label}</span><span className="font-semibold tabular-nums">{d.score}% (ağırlık %{Math.round(d.weight * 100)})</span></div>
                      <div className="h-2 rounded-full bg-slate-100 dark:bg-slate-800"><div className="h-2 rounded-full bg-emerald-500" style={{ width: `${d.score}%` }} /></div>
                      <p className="text-xs text-slate-400 dark:text-slate-500">{d.detail}</p>
                    </div>
                  ))}
                </div>
                <ul className="mt-3 space-y-1 text-xs text-slate-400 dark:text-slate-500">
                  {harmonyResult.notes?.map((n: string, i: number) => <li key={i}>• {n}</li>)}
                </ul>
              </div>
            );
          })()}
        </div>

        <div className="mt-6 rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold">Literatür Taraması</h2>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                OpenAlex + Semantic Scholar / CrossRef: atıf, açık erişim ve konu analizi.
              </p>
            </div>
            <button
              onClick={handleLiterature}
              disabled={litStatus === "running"}
              className="rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-50"
            >
              {litStatus === "running" ? "Aranıyor…" : "Ara ve analiz et"}
            </button>
          </div>
          <div className="mt-3 flex gap-2">
            <input
              value={litQuery}
              onChange={(e) => setLitQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleLiterature()}
              placeholder="Konu girin (örn. missing data imputation)"
              className="flex-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-800 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
            />
          </div>
          {litError && (
            <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700 dark:bg-red-950 dark:text-red-300">{litError}</div>
          )}
          {litResult && (
            <div className="mt-4">
              <div className="grid grid-cols-2 gap-3 text-center sm:grid-cols-4">
                <div className="rounded-lg border border-slate-100 p-3 dark:border-slate-800">
                  <div className="text-xl font-bold tabular-nums">{litResult.insights?.total_found ?? 0}</div>
                  <div className="text-xs text-slate-500">Sonuç</div>
                </div>
                <div className="rounded-lg border border-slate-100 p-3 dark:border-slate-800">
                  <div className="text-xl font-bold tabular-nums">{litResult.insights?.median_citations ?? "-"}</div>
                  <div className="text-xs text-slate-500">Medyan atıf</div>
                </div>
                <div className="rounded-lg border border-slate-100 p-3 dark:border-slate-800">
                  <div className="text-xl font-bold tabular-nums">{Math.round((litResult.insights?.open_access_ratio ?? 0) * 100)}%</div>
                  <div className="text-xs text-slate-500">Açık erişim</div>
                </div>
                <div className="rounded-lg border border-slate-100 p-3 dark:border-slate-800">
                  <div className="text-xl font-bold tabular-nums">{litResult.insights?.year_range ? `${litResult.insights.year_range[0]}–${litResult.insights.year_range[1]}` : "-"}</div>
                  <div className="text-xs text-slate-500">Yıl aralığı</div>
                </div>
              </div>
              <ul className="mt-3 space-y-2 text-sm">
                {litResult.papers?.map((p: any, i: number) => (
                  <li key={i} className="rounded-lg border border-slate-100 px-3 py-2 dark:border-slate-800">
                    <div className="flex justify-between gap-3">
                      <span className="font-medium">{p.title}</span>
                      <span className="shrink-0 text-xs text-slate-500 tabular-nums">{p.year} · {p.cited_by_count} atıf{p.semantic_scholar_citation_count != null ? ` (SS: ${p.semantic_scholar_citation_count})` : ""}{p.open_access ? " · açık erişim" : ""}</span>
                    </div>
                    <div className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                      {p.authors?.slice(0, 3).join(", ")}{p.authors?.length > 3 ? " vd." : ""}{p.source ? ` · ${p.source}` : ""}{p.type ? ` · ${p.type}` : ""}{p.doi ? ` · DOI ${p.doi}` : ""}
                    </div>
                    {p.topics?.length > 0 && (
                      <div className="mt-1 flex flex-wrap gap-1">
                        {p.topics.map((t: string, j: number) => (
                          <span key={j} className="rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-600 dark:bg-slate-800 dark:text-slate-300">{t}</span>
                        ))}
                      </div>
                    )}
                    {p.abstract && <p className="mt-1 text-xs text-slate-500 dark:text-slate-400 line-clamp-2">{p.abstract}</p>}
                  </li>
                ))}
              </ul>
              {litResult.insights?.top_topics && (
                <p className="mt-3 text-xs text-slate-400 dark:text-slate-500">
                  En sık konular: {Object.entries(litResult.insights.top_topics).map(([k, v]: any) => `${k} (${v})`).join(", ")}
                  {litResult.insights?.year_gaps?.length > 0 ? ` · Yıl boşlukları: ${litResult.insights.year_gaps.join(", ")}` : ""}
                </p>
              )}
            </div>
          )}
        </div>

        <footer className="mt-8 text-center text-xs text-slate-400 dark:text-slate-600">
          v1 · Çalışır demo · Sonuçlar risk göstergesidir, kesin karar değildir.
        </footer>
      </section>
    </main>
  );
}
