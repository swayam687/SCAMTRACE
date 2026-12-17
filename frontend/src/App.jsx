import { useCallback, useEffect, useState } from "react";
import { Activity, Lock, Moon, Network, Sun } from "lucide-react";
import logoDark from "./assets/logo-dark.png";
import logoLight from "./assets/logo-light.png";
import { fetchCampaigns, fetchDashboard, fetchHealth, fetchSamples } from "./api";
import CitizenView from "./components/CitizenView";
import ScamDnaExplorer from "./components/ScamDnaExplorer";
import ThreatDashboard from "./components/ThreatDashboard";
import { Switch } from "./components/ui/switch";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./components/ui/tabs";
import { LANGUAGES, TRANSLATIONS } from "./i18n";

const THEME_STORAGE_KEY = "scamtrace_theme";

function getInitialTheme() {
  try {
    const saved = localStorage.getItem(THEME_STORAGE_KEY);
    return saved === "dark" ? "dark" : "light";
  } catch {
    return "light";
  }
}

export default function App() {
  const [lang, setLang] = useState("en");
  const [theme, setTheme] = useState(getInitialTheme);
  const [viewMode, setViewMode] = useState("citizen");
  const [authorityTab, setAuthorityTab] = useState("dna");

  const [samples, setSamples] = useState([]);
  const [campaignsData, setCampaignsData] = useState(null);
  const [dashboardData, setDashboardData] = useState(null);
  const [loadingNetwork, setLoadingNetwork] = useState(false);

  const t = TRANSLATIONS[lang] || TRANSLATIONS.en;

  useEffect(() => {
    const root = document.documentElement;
    if (theme === "dark") {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
    try {
      localStorage.setItem(THEME_STORAGE_KEY, theme);
    } catch {
      // Ignore storage errors in restricted contexts
    }
  }, [theme]);

  const refreshData = useCallback(async () => {
    setLoadingNetwork(true);
    try {
      const [, samplesRes, campaignsRes, dashRes] = await Promise.all([
        fetchHealth(),
        fetchSamples(),
        fetchCampaigns(),
        fetchDashboard(),
      ]);
      setSamples(samplesRes?.samples || []);
      setCampaignsData(campaignsRes);
      setDashboardData(dashRes);
    } catch {
      // Keep UI responsive even if background refresh fails
    } finally {
      setLoadingNetwork(false);
    }
  }, []);

  useEffect(() => {
    refreshData();
  }, [refreshData]);

  return (
    <div className="min-h-screen bg-[#fafaf8] dark:bg-[#0b0f17] ambient-top-glow text-slate-900 dark:text-slate-100 flex flex-col transition-colors duration-150">
      {/* Header with shadcn Switch (Light/Dark) & shadcn Tabs (Citizen View | Authority Portal) */}
      <header className="sticky top-0 z-20 bg-white/95 dark:bg-slate-900/95 border-b border-slate-200 dark:border-slate-800 backdrop-blur-sm transition-colors duration-150">
        <div className="max-w-5xl mx-auto px-3 sm:px-6 py-2 sm:py-2.5 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2.5 sm:gap-3 min-w-0">
            <img
              src={logoLight}
              alt={t.brandName}
              className="h-8 sm:h-10 w-auto shrink-0 select-none dark:hidden"
            />
            <img
              src={logoDark}
              alt={t.brandName}
              className="hidden h-8 sm:h-10 w-auto shrink-0 select-none dark:block"
            />
            <h1 className="sr-only">{t.brandName}</h1>
            <p className="hidden md:block text-xs text-slate-600 dark:text-slate-400 max-w-xs leading-snug border-l border-slate-200 dark:border-slate-700 pl-3">
              {t.brandTagline}
            </p>
          </div>

          <div className="flex items-center gap-1.5 sm:gap-2.5 shrink-0">
            {/* Compact Icon Theme Toggle on Mobile */}
            <button
              type="button"
              onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
              aria-label={theme === "dark" ? "Switch to Light Mode" : "Switch to Dark Mode"}
              className="sm:hidden h-8 w-8 inline-flex items-center justify-center rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/70 text-slate-700 dark:text-sky-300 transition-colors duration-150 cursor-pointer"
            >
              {theme === "dark" ? (
                <Sun className="w-4 h-4 text-amber-400" />
              ) : (
                <Moon className="w-4 h-4 text-slate-600" />
              )}
            </button>

            {/* Full Accessible Light / Dark Switch on Desktop */}
            <div className="hidden sm:inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/70 px-2.5 py-1.5">
              <Sun className="w-3.5 h-3.5 text-amber-500 dark:text-slate-400" aria-hidden="true" />
              <Switch
                checked={theme === "dark"}
                onCheckedChange={(checked) => setTheme(checked ? "dark" : "light")}
                aria-label={theme === "dark" ? "Switch to Light Mode" : "Switch to Dark Mode"}
              />
              <Moon className="w-3.5 h-3.5 text-slate-500 dark:text-sky-300" aria-hidden="true" />
            </div>

            {/* Accessible Citizen View | Authority Portal Tabs */}
            <Tabs value={viewMode} onValueChange={setViewMode}>
              <TabsList aria-label="View mode" className="p-0.5 sm:p-1">
                <TabsTrigger value="citizen" className="px-2 sm:px-3 py-1 sm:py-1.5 text-[11px] sm:text-xs">
                  {t.citizenView}
                </TabsTrigger>
                <TabsTrigger value="authority" className="px-2 sm:px-3 py-1 sm:py-1.5 text-[11px] sm:text-xs">
                  {t.authorityPortal}
                </TabsTrigger>
              </TabsList>
            </Tabs>
          </div>
        </div>

        {/* 10-Language Pill Bar (Zero Extra AI — Instant Static Dictionary) */}
        <div className="bg-[#f4f4f0] dark:bg-slate-950/70 border-t border-slate-200/80 dark:border-slate-800 transition-colors duration-150">
          <div className="max-w-5xl mx-auto px-3 sm:px-6 py-1.5 sm:py-2 flex items-center gap-1.5 overflow-x-auto no-scrollbar">
            {LANGUAGES.map((item) => {
              const active = lang === item.code;
              return (
                <button
                  key={item.code}
                  type="button"
                  onClick={() => setLang(item.code)}
                  className={`shrink-0 min-h-[28px] sm:min-h-[34px] rounded-full px-2.5 sm:px-3 py-0.5 sm:py-1 text-[11px] sm:text-[13px] font-semibold border transition-colors duration-150 cursor-pointer ${
                    active
                      ? "bg-emerald-600 text-white border-emerald-600"
                      : "bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-200 border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800"
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-5xl w-full mx-auto px-4 sm:px-6 py-6 sm:py-8">
        {viewMode === "citizen" ? (
          <CitizenView t={t} samples={samples} />
        ) : (
          <div className="space-y-6">
            {/* Authority Restricted Notice + Technical Badges */}
            <section className="rounded-xl bg-slate-900 dark:bg-slate-900 border border-slate-800 text-white p-4 sm:p-5 flex flex-wrap items-center justify-between gap-4">
              <div className="space-y-1 max-w-2xl">
                <div className="inline-flex items-center gap-1.5 text-sm font-semibold text-white">
                  <Lock className="w-4 h-4 text-emerald-400" />
                  {t.authorityBannerTitle}
                </div>
                <p className="text-xs sm:text-sm text-slate-300">{t.authorityBannerNote}</p>
              </div>

              <div className="flex flex-wrap gap-2">
                <span className="rounded-md border border-slate-700 bg-slate-800 px-2.5 py-1 font-mono text-[11px] font-semibold text-slate-200">
                  PARAM-2 · 1024D
                </span>
                <span className="rounded-md border border-emerald-500/40 bg-emerald-500/15 px-2.5 py-1 text-[11px] font-semibold text-emerald-200">
                  PII Scrubbed
                </span>
              </div>
            </section>

            {/* Accessible Authority Portal Sub-Tabs */}
            <Tabs value={authorityTab} onValueChange={setAuthorityTab} className="space-y-5">
              <TabsList>
                <TabsTrigger value="dna" className="gap-2 px-4 py-2 text-xs sm:text-sm">
                  <Network className="w-4 h-4" />
                  {t.tabDna}
                </TabsTrigger>
                <TabsTrigger value="dashboard" className="gap-2 px-4 py-2 text-xs sm:text-sm">
                  <Activity className="w-4 h-4" />
                  {t.tabDashboard}
                </TabsTrigger>
              </TabsList>

              <TabsContent value="dna">
                <ScamDnaExplorer
                  campaignsData={campaignsData}
                  loading={loadingNetwork}
                  onRefresh={refreshData}
                />
              </TabsContent>

              <TabsContent value="dashboard">
                <ThreatDashboard
                  dashboardData={dashboardData}
                  loading={loadingNetwork}
                  onRefresh={refreshData}
                  isDark={theme === "dark"}
                />
              </TabsContent>
            </Tabs>
          </div>
        )}
      </main>

      {/* Subtle Footer Credit */}
      <footer className="border-t border-slate-200/80 dark:border-slate-800/80 py-4 px-4 sm:px-6 text-center text-xs text-slate-500 dark:text-slate-400">
        {t.footerCredit}
      </footer>
    </div>
  );
}
