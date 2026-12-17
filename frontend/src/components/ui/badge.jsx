import { cn } from "../../lib/utils";

const VARIANT_CLASSES = {
  default: "bg-slate-900 text-white dark:bg-slate-100 dark:text-slate-900 border-transparent",
  secondary: "bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-200 border-slate-200 dark:border-slate-700",
  outline: "bg-transparent text-slate-700 dark:text-slate-200 border-slate-200 dark:border-slate-700",
  success: "bg-emerald-50 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300 border-emerald-200 dark:border-emerald-500/40",
};

export function Badge({ className, variant = "secondary", ...props }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium transition-colors duration-150",
        VARIANT_CLASSES[variant] || VARIANT_CLASSES.secondary,
        className
      )}
      {...props}
    />
  );
}
