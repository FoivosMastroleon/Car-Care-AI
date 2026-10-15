import type { RuleScope } from "@/types";

export type RuleKind = "default" | "customized" | "custom";

export const ruleKind = (rule: { scope: RuleScope; isCustomized?: boolean }): RuleKind =>
  rule.scope === "custom" ? "custom" : rule.isCustomized ? "customized" : "default";

export const RULE_KIND_LABELS: Record<RuleKind, string> = {
  default: "Default",
  customized: "Customized",
  custom: "Your rule",
};

// "every 8,000 km / 6 months", or "" when the rule has no interval.
export const formatInterval = (intervalKm: number | null, intervalMonths: number | null) => {
  const parts = [
    intervalKm != null ? `${intervalKm.toLocaleString()} km` : null,
    intervalMonths != null ? `${intervalMonths} ${intervalMonths === 1 ? "month" : "months"}` : null,
  ].filter(Boolean);
  return parts.length ? `every ${parts.join(" / ")}` : "";
};
