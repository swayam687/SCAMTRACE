import { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardPaste,
  ExternalLink,
  GitBranch,
  Globe,
  Globe2,
  Info,
  Lock,
  Network,
  Phone,
  Search,
  ShieldAlert,
  X,
} from "lucide-react";
import { analyzeMessage } from "../api";
import { safeExternalUrl } from "../lib/utils";
import CountUp from "./reactbits/CountUp";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "./ui/accordion";

const DNA_LANG_LABELS = {
  hi: "Hindi",
  kn: "Kannada",
  ta: "Tamil",
  en: "English",
  hinglish: "Hinglish",
  mr: "Marathi",
  te: "Telugu",
  bn: "Bengali",
  gu: "Gujarati",
  ml: "Malayalam",
  pa: "Punjabi",
};

export default function CitizenView({ t, samples }) {
  const [message, setMessage] = useState("");
  const [showExamples, setShowExamples] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [proofValue, setProofValue] = useState("");

  async function runCheck(text) {
    const trimmed = text.trim();
    if (trimmed.length < 3) {
      setError(t.minLengthError);
      return;
    }

    setLoading(true);
    setError("");
    setProofValue("");
    try {
      const data = await analyzeMessage({
        message: trimmed,
        saveToDna: false,
      });
      setResult(data);
    } catch (err) {
      setError(err.message || "Unable to check message right now.");
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e) {
    e.preventDefault();
    runCheck(message);
  }

  function handleSampleClick(sample) {
    setMessage(sample.message);
    runCheck(sample.message);
  }

  async function handlePaste() {
    setError("");
    try {
      const text = await navigator.clipboard.readText();
      if (text) {
        setMessage(text);
      }
    } catch {
      setError(t.clipboardUnavailable);
    }
  }

  function handleClear() {
    setMessage("");
    setResult(null);
    setError("");
    setProofValue("");
  }

  const pct = result
    ? Math.min(100, Math.max(0, Math.round((result.top_score || 0) * 100)))
    : 0;
  const matchState = result?.match_state;
  const topMatch = result?.matches?.[0] || null;
  const otherMatches = result?.matches?.slice(1, 4) || [];
  const scamDna = result?.scam_dna || null;
  const dnaLangCount = scamDna?.languages_involved?.length || 0;

  let statusConfig = null;
  if (matchState === "KNOWN_REFERENCE_MATCH") {
    statusConfig = {
      cardBorder: "border-red-300 dark:border-red-500/50",
      bannerBg: "bg-red-600 text-white",
      barFill: "bg-red-600 dark:bg-red-500",
      barTrack: "bg-red-100 dark:bg-red-950/60",
      title: t.verdictHighTitle,
      barSuffixLabel: t.verdictHighBar,
      subLabel: t.verdictHighSub,
      Icon: ShieldAlert,
    };
  } else if (matchState === "RELATED_PATTERN") {
    statusConfig = {
      cardBorder: "border-amber-300 dark:border-amber-500/50",
      bannerBg: "bg-amber-500 text-slate-950",
      barFill: "bg-amber-500 dark:bg-amber-400",
      barTrack: "bg-amber-100 dark:bg-amber-950/60",
      title: t.verdictWarnTitle,
      barSuffixLabel: t.verdictWarnBar,
      subLabel: t.verdictWarnSub,
      Icon: AlertTriangle,
    };
  } else if (result) {
    statusConfig = {
      cardBorder: "border-emerald-300 dark:border-emerald-500/40",
      bannerBg: "bg-emerald-700 text-white",
      barFill: "bg-emerald-600",
      barTrack: "bg-slate-200 dark:bg-slate-800",
      title: t.verdictSafeTitle,
      barSuffixLabel: "",
      subLabel: t.verdictSafeSub,
      Icon: Info,
    };
  }

  return (
    <div className="space-y-6">
      {/* Editorial Serif Hero + Step 1 Input Card */}
      <div className="max-w-3xl mx-auto space-y-5">
        <div className="text-center space-y-1.5 pt-1">
          <h2 className="font-serif text-4xl sm:text-5xl font-normal tracking-[-0.02em] text-slate-950 dark:text-white leading-[1.08]">
            {t.heroTitle}
          </h2>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            {t.languagesNote}
          </p>
        </div>

        <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/95 p-4 sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <label
              htmlFor="citizen-message-box"
              className="text-sm sm:text-base font-semibold text-slate-900 dark:text-white"
            >
              {t.stepHeading}
            </label>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={handlePaste}
                className="min-h-[36px] inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 hover:bg-slate-100 dark:hover:bg-slate-700 px-3 py-1.5 text-xs font-medium text-slate-700 dark:text-slate-200 transition-colors duration-150 cursor-pointer"
              >
                <ClipboardPaste className="w-3.5 h-3.5" />
                {t.pasteButton}
              </button>
              {(message || result) && (
                <button
                  type="button"
                  onClick={handleClear}
                  className="min-h-[36px] inline-flex items-center gap-1 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 hover:bg-slate-50 dark:hover:bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-600 dark:text-slate-300 transition-colors duration-150 cursor-pointer"
                >
                  <X className="w-3.5 h-3.5" />
                  {t.clearButton}
                </button>
              )}
            </div>
          </div>

          <form onSubmit={handleSubmit} className="space-y-3.5">
            <textarea
              id="citizen-message-box"
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              rows={4}
              maxLength={2000}
              placeholder={t.inputPlaceholder}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-[#fafaf8] dark:bg-slate-950 px-3.5 py-3 text-[15px] leading-relaxed text-slate-900 dark:text-slate-100 placeholder-slate-400 dark:placeholder-slate-500 focus:border-emerald-600 dark:focus:border-emerald-500 focus:bg-white dark:focus:bg-slate-950 focus:outline-none focus:ring-2 focus:ring-emerald-600/20 transition-colors duration-150"
            />

            <button
              type="submit"
              disabled={loading}
              className="w-full sm:w-auto min-h-[44px] inline-flex items-center justify-center gap-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 active:bg-emerald-800 disabled:opacity-60 px-6 py-2.5 text-[15px] font-semibold text-white transition-colors duration-150 cursor-pointer"
            >
              <Search className="w-4 h-4" />
              {loading ? t.checkingButton : t.checkButton}
            </button>
          </form>

          {error && (
            <p
              role="alert"
              className="mt-3 rounded-lg border border-red-200 dark:border-red-500/40 bg-red-50 dark:bg-red-950/40 px-3.5 py-2.5 text-sm text-red-800 dark:text-red-200"
            >
              {error}
            </p>
          )}

          {/* Compact Sample Chips */}
          <div className="mt-5 pt-4 border-t border-slate-100 dark:border-slate-800">
            <div className="flex items-center justify-between gap-2 mb-2.5">
              <span className="text-xs font-medium text-slate-600 dark:text-slate-400">
                {t.tryExample}
              </span>
              <button
                type="button"
                onClick={() => setShowExamples((v) => !v)}
                className="text-xs font-medium text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 cursor-pointer"
              >
                {showExamples ? t.hideExamples : t.showExamples}
              </button>
            </div>

            {showExamples && (
              <div className="flex items-center gap-2 overflow-x-auto pb-1">
                {samples.map((sample) => (
                  <button
                    key={sample.id}
                    type="button"
                    onClick={() => handleSampleClick(sample)}
                    disabled={loading}
                    className={`shrink-0 min-h-[38px] rounded-full border px-3.5 py-1.5 text-xs font-medium transition-colors duration-150 cursor-pointer ${
                      sample.is_benign
                        ? "border-emerald-300 dark:border-emerald-500/40 bg-emerald-50 dark:bg-emerald-950/40 text-emerald-900 dark:text-emerald-200 hover:bg-emerald-100 dark:hover:bg-emerald-900/50"
                        : "border-slate-200 dark:border-slate-700 bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200 hover:bg-slate-200 dark:hover:bg-slate-700"
                    }`}
                  >
                    {t.sampleLabels?.[sample.id] || sample.label}
                  </button>
                ))}
              </div>
            )}
          </div>
        </section>
      </div>

      {/* Step 2: Desktop 2-Column Result Layout (Verdict Card + Compact Scam DNA Card) / Mobile Stacked */}
      {result && statusConfig && (
        <div
          aria-live="polite"
          className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start"
        >
          {/* Main Verdict & Match % Card */}
          <section
            className={`lg:col-span-8 rounded-xl border overflow-hidden bg-white dark:bg-slate-900 ${statusConfig.cardBorder}`}
          >
            {/* Solid Colored Verdict Banner */}
            <div className={`px-4 sm:px-6 py-4 flex items-start gap-3 ${statusConfig.bannerBg}`}>
              <statusConfig.Icon className="w-6 h-6 shrink-0 mt-0.5" />
              <div>
                <h3 className="text-lg sm:text-xl font-bold leading-snug">
                  {statusConfig.title}
                </h3>
                <p className="text-sm opacity-95 mt-0.5">{statusConfig.subLabel}</p>
              </div>
            </div>

            <div className="divide-y divide-slate-200 dark:divide-slate-800">
              {/* Match Progress Bar + Privacy Note */}
              {(statusConfig.barSuffixLabel || result.privacy?.pii_detected) && (
                <div className="p-4 sm:px-6 space-y-3">
                  {statusConfig.barSuffixLabel && (
                    <div className="space-y-1.5">
                      <div className="flex items-center justify-between text-sm font-semibold text-slate-900 dark:text-slate-100">
                        <span>
                          <CountUp
                            key={`${result.top_score}-${result.match_state}-lbl`}
                            to={pct}
                            duration={0.4}
                            suffix="%"
                          />{" "}
                          {statusConfig.barSuffixLabel}
                        </span>
                        <CountUp
                          key={`${result.top_score}-${result.match_state}-val`}
                          to={pct}
                          duration={0.4}
                          suffix="%"
                          className="font-bold"
                        />
                      </div>
                      <div className={`h-2.5 w-full rounded-full overflow-hidden ${statusConfig.barTrack}`}>
                        <div
                          className={`h-full rounded-full transition-all duration-300 ease-out ${statusConfig.barFill}`}
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  )}

                  {result.privacy?.pii_detected && (
                    <p className="inline-flex items-center gap-1.5 text-xs text-slate-600 dark:text-slate-400">
                      <Lock className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400 shrink-0" />
                      <span>{t.privacyProtected}</span>
                    </p>
                  )}

                  {result.is_cached_sample_fallback && (
                    <div className="pt-0.5">
                      <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-300 dark:border-amber-500/40 bg-amber-50 dark:bg-amber-950/40 px-2.5 py-0.5 text-[11px] font-medium text-amber-900 dark:text-amber-200">
                        {result.cache_notice || "Cached Param 2 vector — event API key expired"}
                      </span>
                    </div>
                  )}
                </div>
              )}

              {/* What To Do Now */}
              <div className="p-4 sm:px-6 space-y-4">
                <h4 className="text-base font-bold text-slate-900 dark:text-white">
                  {t.whatToDoTitle}
                </h4>

                <ul className="space-y-2.5">
                  {t.safetyBullets.map((bullet, idx) => (
                    <li
                      key={idx}
                      className="flex items-start gap-2.5 text-sm sm:text-[15px] leading-relaxed text-slate-800 dark:text-slate-200"
                    >
                      <CheckCircle2 className="w-5 h-5 text-emerald-600 dark:text-emerald-400 shrink-0 mt-0.5" />
                      <span>{bullet}</span>
                    </li>
                  ))}
                </ul>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
                  <a
                    href="tel:1930"
                    className="min-h-[46px] inline-flex items-center justify-center gap-2 rounded-lg bg-red-600 hover:bg-red-700 px-4 py-2.5 text-sm font-semibold text-white transition-colors duration-150"
                  >
                    <Phone className="w-4 h-4 shrink-0" />
                    <span>{t.call1930}</span>
                  </a>
                  <a
                    href="https://sancharsaathi.gov.in/"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="min-h-[46px] inline-flex items-center justify-center gap-2 rounded-lg bg-slate-900 hover:bg-slate-800 dark:bg-slate-100 dark:hover:bg-white px-4 py-2.5 text-sm font-semibold text-white dark:text-slate-900 transition-colors duration-150"
                  >
                    <Globe className="w-4 h-4 shrink-0" />
                    <span>{t.reportChakshu}</span>
                  </a>
                </div>
              </div>

              {/* Collapsible View Official Proof Accordion */}
              <Accordion
                type="single"
                collapsible
                value={proofValue}
                onValueChange={setProofValue}
              >
                <AccordionItem value="official-proof" className="border-b-0">
                  <AccordionTrigger className="px-4 sm:px-6 min-h-[44px]">
                    <span>{proofValue === "official-proof" ? t.hideProof : t.viewProof}</span>
                  </AccordionTrigger>
                  <AccordionContent className="px-4 sm:px-6 border-t border-slate-100 dark:border-slate-800 space-y-3 bg-slate-50/70 dark:bg-slate-950/60">
                    {matchState !== "NO_VERIFIED_MATCH" && topMatch ? (
                      <>
                        {t.proofLanguageNote && (
                          <p className="text-xs text-slate-600 dark:text-slate-400">
                            {t.proofLanguageNote}
                          </p>
                        )}
                        <div className="rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-3.5 space-y-1.5">
                          <div className="text-xs font-medium text-slate-500 dark:text-slate-400">
                            {t.proofAdvisoryLabel} · <span className="font-mono">{topMatch.id}</span>
                          </div>
                          <div className="font-semibold text-slate-900 dark:text-white">
                            {topMatch.title}
                          </div>
                          <div className="text-xs text-slate-600 dark:text-slate-300 flex flex-wrap gap-x-4 gap-y-1">
                            <span>
                              <strong>{t.proofSourceLabel}:</strong> {topMatch.source_name}
                            </span>
                            <span>
                              <strong>{t.proofDateLabel}:</strong> {topMatch.publication_date}
                            </span>
                          </div>
                          <div className="pt-1">
                            <a
                              href={safeExternalUrl(topMatch.source_url)}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-700 dark:text-emerald-400 hover:underline underline-offset-2"
                            >
                              {t.proofOpenLink}
                              <ExternalLink className="w-3.5 h-3.5" />
                            </a>
                          </div>
                        </div>

                        {otherMatches.length > 0 && (
                          <div className="space-y-1.5">
                            <div className="text-xs font-medium text-slate-500 dark:text-slate-400">
                              {t.proofOtherMatches}
                            </div>
                            <ul className="divide-y divide-slate-200 dark:divide-slate-800 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
                              {otherMatches.map((m) => (
                                <li
                                  key={m.id}
                                  className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 text-xs"
                                >
                                  <span className="font-medium text-slate-800 dark:text-slate-200">
                                    {m.title} ({m.source_name})
                                  </span>
                                  <a
                                    href={safeExternalUrl(m.source_url)}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="inline-flex items-center gap-1 text-emerald-700 dark:text-emerald-400 hover:underline font-medium shrink-0"
                                  >
                                    {m.publication_date}
                                    <ExternalLink className="w-3 h-3" />
                                  </a>
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </>
                    ) : (
                      <p className="text-xs text-slate-600 dark:text-slate-400">
                        {t.noOfficialProof}
                      </p>
                    )}
                  </AccordionContent>
                </AccordionItem>
              </Accordion>
            </div>
          </section>

          {/* Compact Scam DNA Status Card (Side-by-side on desktop, stacked on mobile) */}
          <aside className="lg:col-span-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 space-y-4">
            <div className="flex items-center justify-between gap-2">
              <div className="inline-flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
                <Network className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
                <span>{t.dnaCardHeading}</span>
              </div>
              {scamDna && (
                <span className="font-mono text-xs font-semibold px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200 border border-slate-200 dark:border-slate-700">
                  {scamDna.cluster_id}
                </span>
              )}
            </div>

            {scamDna ? (
              <div className="space-y-3.5">
                <p className="text-base font-bold text-slate-900 dark:text-white leading-snug">
                  {t.dnaFoundPrefix}{" "}
                  <span className="tabular-nums text-emerald-700 dark:text-emerald-400">
                    {dnaLangCount}
                  </span>{" "}
                  {dnaLangCount === 1 ? t.dnaFoundSingular : t.dnaFoundSuffix}
                </p>

                <div className="flex flex-wrap gap-1.5">
                  {(scamDna.languages_involved || []).map((code) => (
                    <span
                      key={code}
                      className="inline-flex items-center gap-1 rounded-md border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2.5 py-1 text-xs font-medium text-slate-800 dark:text-slate-200"
                    >
                      <Globe2 className="w-3 h-3 text-slate-500 dark:text-slate-400" />
                      {DNA_LANG_LABELS[code] || code}
                    </span>
                  ))}
                </div>

                <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center gap-2 text-xs text-slate-600 dark:text-slate-400">
                  <GitBranch className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400 shrink-0" />
                  <span className="tabular-nums">
                    <strong className="text-slate-900 dark:text-slate-200">
                      {scamDna.related_report_count}
                    </strong>{" "}
                    {t.dnaReportsCount}
                  </span>
                </div>

                {scamDna.linked_advisory && (
                  <div className="rounded-lg border border-slate-200 dark:border-slate-800 bg-[#fafaf8] dark:bg-slate-950 p-3 text-xs space-y-1">
                    <div className="font-semibold text-slate-900 dark:text-white">
                      {scamDna.linked_advisory.title}
                    </div>
                    <div className="text-slate-600 dark:text-slate-400">
                      {scamDna.linked_advisory.source_name}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="space-y-2">
                <p className="text-sm font-semibold text-slate-800 dark:text-slate-200">
                  {t.dnaNoMatchTitle}
                </p>
                <p className="text-xs leading-relaxed text-slate-600 dark:text-slate-400">
                  {t.dnaNoMatchSub}
                </p>
              </div>
            )}
          </aside>
        </div>
      )}
    </div>
  );
}
