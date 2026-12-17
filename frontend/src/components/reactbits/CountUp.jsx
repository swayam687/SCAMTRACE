import { useEffect, useState } from "react";

/**
 * Lightweight Tailwind/JS CountUp adapted from @react-bits (under 0.5s, reduced-motion safe).
 */
export default function CountUp({
  to = 0,
  from = 0,
  duration = 0.4,
  className = "",
  suffix = "",
}) {
  const [displayValue, setDisplayValue] = useState(from);

  useEffect(() => {
    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (prefersReduced || duration <= 0) {
      setDisplayValue(to);
      return undefined;
    }

    let frameId = null;
    const startTime = performance.now();
    const totalMs = Math.min(duration, 0.48) * 1000;

    function tick(now) {
      const elapsed = now - startTime;
      const progress = Math.min(elapsed / totalMs, 1);
      // Fast exponential ease-out
      const eased = 1 - Math.pow(1 - progress, 3);
      const current = Math.round(from + (to - from) * eased);
      setDisplayValue(current);

      if (progress < 1) {
        frameId = requestAnimationFrame(tick);
      }
    }

    frameId = requestAnimationFrame(tick);
    return () => {
      if (frameId !== null) cancelAnimationFrame(frameId);
    };
  }, [from, to, duration]);

  return (
    <span className={`tabular-nums ${className}`}>
      {displayValue}
      {suffix}
    </span>
  );
}
