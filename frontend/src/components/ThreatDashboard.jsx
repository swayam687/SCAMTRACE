import {
  Activity,
  Database,
  ExternalLink,
  Globe2,
  Layers,
  Network,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import { safeExternalUrl } from "../lib/utils";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Sector,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const PIE_COLORS = ["#059669", "#0f172a", "#0284c7", "#d97706", "#64748b", "#475569"];
const PIE_COLORS_DARK = ["#34d399", "#38bdf8", "#fbbf24", "#94a3b8", "#6ee7b7", "#cbd5e1"];

export default function ThreatDashboard({ dashboardData, loading, onRefresh, isDark = false }) {
  if (!dashboardData) {
    return (
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-8 text-center text-sm text-slate-500 dark:text-slate-400">
        Loading threat intelligence metrics...
      </div>
    );
  }

  const categoryData = (dashboardData.category_breakdown || []).map((c) => ({
    name: c.category,
    advisories: c.verified_pattern_count,
    dnaReports: c.dna_report_count,
  }));

  const languageData = (dashboardData.language_distribution || []).map((l) => ({
    name: l.language.toUpperCase(),
    value: l.report_count,
  }));

  const maxSourceCount = Math.max(
    1,
    ...(dashboardData.source_coverage || []).map((s) => s.pattern_count)
  );

  const axisTickColor = isDark ? "#cbd5e1" : "#334155";
  const gridStroke = isDark ? "#1e293b" : "#e2e8f0";
  const tooltipStyle = {
    backgroundColor: isDark ? "#0f172a" : "#ffffff",
    borderColor: isDark ? "#334155" : "#e2e8f0",
    borderRadius: "8px",
    fontSize: "12px",
    color: isDark ? "#f8fafc" : "#0f172a",
  };
  const piePalette = isDark ? PIE_COLORS_DARK : PIE_COLORS;

  return (
    <div className="space-y-5">
      {/* Header + Refresh */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Activity className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
            Threat Intelligence Dashboard
          </h2>
          <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400">
            Coverage across indexed official advisories, Scam DNA language clusters, and verified sources.
          </p>
        </div>
        <button
          type="button"
          onClick={onRefresh}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 hover:bg-slate-50 dark:hover:bg-slate-700 px-3 py-2 text-xs font-semibold text-slate-700 dark:text-slate-200 transition-colors duration-150 cursor-pointer"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh Stats
        </button>
      </div>

      {/* KPI Summary Strip */}
      <section className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500 dark:text-slate-400">
            <span>Verified References</span>
            <Database className="w-4 h-4 text-slate-500 dark:text-slate-400" />
          </div>
          <div className="text-2xl font-bold tabular-nums text-slate-900 dark:text-white mt-2">
            {dashboardData.total_verified_references}
          </div>
          <div className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Official scam advisories
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500 dark:text-slate-400">
            <span>Verified Sources</span>
            <ShieldCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
          </div>
          <div className="text-2xl font-bold tabular-nums text-slate-900 dark:text-white mt-2">
            {dashboardData.total_sources}
          </div>
          <div className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            I4C, RBI, PIB, DoT, NPCI &amp; IFCN
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500 dark:text-slate-400">
            <span>Scam DNA Clusters</span>
            <Network className="w-4 h-4 text-slate-500 dark:text-slate-400" />
          </div>
          <div className="text-2xl font-bold tabular-nums text-slate-900 dark:text-white mt-2">
            {dashboardData.total_dna_clusters}
          </div>
          <div className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Grouped at ≥ 0.75 similarity
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500 dark:text-slate-400">
            <span>Scrubbed DNA Reports</span>
            <Globe2 className="w-4 h-4 text-slate-500 dark:text-slate-400" />
          </div>
          <div className="text-2xl font-bold tabular-nums text-slate-900 dark:text-white mt-2">
            {dashboardData.total_dna_reports}
          </div>
          <div className="text-xs text-slate-500 dark:text-slate-400 mt-1 tabular-nums">
            {dashboardData.demo_seed_reports} demo · {dashboardData.user_submitted_reports} live
          </div>
        </div>
      </section>

      {/* Recharts Visualizations */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Scam Category BarChart (Recharts) */}
        <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2 mb-4">
            <Layers className="w-4 h-4 text-slate-600 dark:text-slate-300" />
            Scam Category Breakdown
          </h3>
          <div className="w-full h-[360px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={categoryData}
                layout="vertical"
                margin={{ top: 4, right: 16, left: 8, bottom: 4 }}
                accessibilityLayer
                role="img"
                aria-label="Scam category breakdown bar chart"
              >
                <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} horizontal={false} />
                <XAxis
                  type="number"
                  allowDecimals={false}
                  tick={{ fill: axisTickColor, fontSize: 11 }}
                />
                <YAxis
                  type="category"
                  dataKey="name"
                  width={160}
                  tick={{ fill: axisTickColor, fontSize: 11 }}
                />
                <Tooltip contentStyle={tooltipStyle} />
                <Bar
                  dataKey="advisories"
                  name="Verified Advisories"
                  fill={isDark ? "#10b981" : "#0f172a"}
                  radius={[0, 4, 4, 0]}
                  barSize={14}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        {/* Language Distribution PieChart (Recharts) + Source Coverage */}
        <div className="space-y-5">
          <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2 mb-3">
              <Globe2 className="w-4 h-4 text-slate-600 dark:text-slate-300" />
              Scam DNA Language Distribution
            </h3>
            <div className="w-full h-[220px]">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart accessibilityLayer role="img" aria-label="Scam DNA language distribution pie chart">
                  <Pie
                    data={languageData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={45}
                    outerRadius={76}
                    paddingAngle={2}
                    shape={(props) => (
                      <Sector
                        {...props}
                        fill={piePalette[props.index % piePalette.length]}
                      />
                    )}
                  />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Legend wrapperStyle={{ fontSize: "12px" }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </section>

          <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2 mb-4">
              <ShieldCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
              Verified Source Coverage
            </h3>
            <div className="space-y-3">
              {(dashboardData.source_coverage || []).map((src) => {
                const pct = Math.round((src.pattern_count / maxSourceCount) * 100);
                return (
                  <div key={src.source_id} className="space-y-1">
                    <div className="flex items-center justify-between text-xs">
                      <a
                        href={safeExternalUrl(src.url)}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 font-medium text-slate-800 dark:text-slate-200 hover:text-emerald-700 dark:hover:text-emerald-400"
                      >
                        <span>{src.short_name}</span>
                        <ExternalLink className="w-3 h-3 opacity-60" />
                      </a>
                      <span className="tabular-nums text-slate-600 dark:text-slate-400">
                        {src.pattern_count} records
                      </span>
                    </div>
                    <div className="h-2 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                      <div
                        className="h-full rounded-full bg-emerald-600 dark:bg-emerald-500"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </section>
        </div>
      </div>

      {/* Recent Clusters Table */}
      <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white">
            Recent Scam DNA Clusters
          </h3>
        </div>
        <div className="overflow-x-auto px-5 pb-3">
          <table className="w-full text-left text-xs">
            <thead className="text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800">
              <tr>
                <th className="py-2.5 pr-4">Cluster</th>
                <th className="py-2.5 pr-4">Linked Advisory</th>
                <th className="py-2.5 pr-4">Languages</th>
                <th className="py-2.5 text-right">Reports</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
              {(dashboardData.recent_clusters || []).map((c) => (
                <tr key={c.cluster_id}>
                  <td className="py-2.5 pr-4 font-mono font-bold text-slate-900 dark:text-white">
                    {c.cluster_id}
                  </td>
                  <td className="py-2.5 pr-4 text-slate-800 dark:text-slate-200 font-medium">
                    {c.linked_advisory ? (
                      <span>
                        <span className="font-mono text-emerald-700 dark:text-emerald-400">
                          {c.linked_advisory.id}
                        </span>{" "}
                        · {c.linked_advisory.title}
                      </span>
                    ) : (
                      <span className="text-slate-400">Emerging Pattern</span>
                    )}
                  </td>
                  <td className="py-2.5 pr-4">
                    <div className="flex flex-wrap gap-1">
                      {c.languages_involved.map((l) => (
                        <span
                          key={l}
                          className="rounded bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 px-1.5 py-0.5 text-[11px] text-slate-700 dark:text-slate-300"
                        >
                          {l}
                        </span>
                      ))}
                    </div>
                  </td>
                  <td className="py-2.5 text-right tabular-nums font-bold text-slate-900 dark:text-white">
                    {c.related_report_count}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
