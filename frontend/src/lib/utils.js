import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs) {
  return twMerge(clsx(inputs));
}

export function safeExternalUrl(url) {
  if (typeof url !== "string" || !url.trim()) {
    return "#";
  }
  try {
    const parsed = new URL(url);
    if (parsed.protocol === "https:" || parsed.protocol === "http:") {
      return parsed.href;
    }
  } catch {
    // Reject malformed or dangerous URI schemes (e.g., javascript:, data:)
  }
  return "#";
}
