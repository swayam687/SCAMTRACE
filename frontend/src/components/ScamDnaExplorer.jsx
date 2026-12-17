import { ExternalLink, GitBranch, Globe2, RefreshCw, ShieldCheck } from "lucide-react";
import { safeExternalUrl } from "../lib/utils";
import { Badge } from "./ui/badge";

const LANG_LABELS = {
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

export default function ScamDnaExplorer({
  campaignsData,
  loading,
  onRefresh,
  highlightedClusterId,
}) {
  const clusters = campaignsData?.clusters || [];

  return (
    <div className="space-y-5">
      {/* Header Summary */}
      <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1">
          <h2 className="text-lg font-bold text-slate-900 dark:text-white">
            Scam DNA Cross-Lingual Clusters
          </h2>
          <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 max-w-2xl">
            Regional variants (similarity ≥ 0.75) grouped automatically and linked to one canonical official advisory.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <div className="text-right">
            <div className="text-xs text-slate-500 dark:text-slate-400">Active Clusters</div>
            <div className="text-lg font-bold tabular-nums text-slate-900 dark:text-white">
              {campaignsData?.cluster_count ?? 0}{" "}
              <span className="text-xs font-normal text-slate-500 dark:text-slate-400">
                ({campaignsData?.total_reports ?? 0} reports)
              </span>
            </div>
          </div>
          <button
            type="button"
            onClick={onRefresh}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 hover:bg-slate-50 dark:hover:bg-slate-700 px-3 py-2 text-xs font-semibold text-slate-700 dark:text-slate-200 transition-colors duration-150 cursor-pointer"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        </div>
      </section>

      {clusters.length === 0 ? (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-8 text-center text-sm text-slate-500 dark:text-slate-400">
          No Scam DNA clusters available yet.
        </div>
      ) : (
        <div className="space-y-5">
          {clusters.map((cluster) => {
            const isHighlighted = highlightedClusterId === cluster.cluster_id;
            const advisory = cluster.linked_advisory;
            return (
              <article
                key={cluster.cluster_id}
                className={`rounded-xl border bg-white dark:bg-slate-900 overflow-hidden ${
                  isHighlighted
                    ? "border-emerald-500 ring-2 ring-emerald-500/20"
                    : "border-slate-200 dark:border-slate-800"
                }`}
              >
                {/* Cluster Header + Linked Official Advisory */}
                <div className="p-4 sm:p-5 border-b border-slate-200 dark:border-slate-800 flex flex-wrap items-start justify-between gap-4">
                  <div className="space-y-2.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant="default" className="font-mono font-bold">
                        {cluster.cluster_id}
                      </Badge>
                      <span className="inline-flex items-center gap-1 text-xs font-semibold text-slate-700 dark:text-slate-200">
                        <GitBranch className="size-3.5 text-emerald-600 dark:text-emerald-400" />
                        <span className="tabular-nums">{cluster.related_report_count}</span> linked reports
                      </span>
                    </div>

                    <div className="flex flex-wrap items-center gap-1.5">
                      <Globe2 className="size-3.5 text-slate-400 mr-0.5" />
                      {cluster.languages_involved.map((lang) => (
                        <Badge key={lang} variant="secondary">
                          {LANG_LABELS[lang] || lang} ({lang})
                        </Badge>
                      ))}
                    </div>
                  </div>

                  {advisory && (
                    <div className="rounded-lg border border-emerald-200 dark:border-emerald-500/30 bg-emerald-50/70 dark:bg-emerald-950/25 px-3.5 py-2.5 max-w-md">
                      <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-800 dark:text-emerald-300">
                        <ShieldCheck className="w-3.5 h-3.5" />
                        Official Advisory · <span className="font-mono">{advisory.id}</span>
                      </div>
                      <div className="text-xs font-semibold text-slate-900 dark:text-white mt-1">
                        {advisory.title}
                      </div>
                      <div className="flex flex-wrap items-center gap-2 mt-1 text-[11px] text-slate-600 dark:text-slate-400">
                        <span>{advisory.source_name}</span>
                        <span>· {advisory.publication_date}</span>
                        <a
                          href={safeExternalUrl(advisory.source_url)}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 text-emerald-700 dark:text-emerald-400 hover:underline font-semibold"
                        >
                          Source
                          <ExternalLink className="w-3 h-3" />
                        </a>
                      </div>
                    </div>
                  )}
                </div>

                {/* Regional Variants List */}
                <div className="grid grid-cols-1 md:grid-cols-3 divide-y md:divide-y-0 md:divide-x divide-slate-200 dark:divide-slate-800">
                  {cluster.reports.map((rep) => (
                    <div
                      key={rep.report_id}
                      className="p-4 flex flex-col justify-between gap-3 bg-slate-50/40 dark:bg-slate-950/40"
                    >
                      <div className="space-y-2">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-semibold text-slate-700 dark:text-slate-200">
                            {LANG_LABELS[rep.detected_language] || rep.detected_language} ·{" "}
                            {rep.detected_script}
                          </span>
                          <Badge variant={rep.is_demo_seed ? "outline" : "success"} className="text-[11px]">
                            {rep.is_demo_seed ? "Illustrative demo" : "Live report"}
                          </Badge>
                        </div>

                        <p className="text-xs sm:text-[13px] text-slate-800 dark:text-slate-200 leading-relaxed">
                          {rep.scrubbed_text}
                        </p>
                      </div>

                      <div className="pt-2 border-t border-slate-200/70 dark:border-slate-800 flex items-center justify-between text-[11px] text-slate-500 dark:text-slate-400">
                        <span className="font-mono">{rep.report_id}</span>
                        <span className="tabular-nums font-semibold text-emerald-700 dark:text-emerald-400">
                          {rep.top_matched_pattern_id || "Clustered"} ·{" "}
                          {Number(rep.similarity_to_pattern).toFixed(2)}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
