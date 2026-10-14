import { z } from "zod";

const ruleFields = z.object({
  ruleName: z.string().trim().min(1, "Required").max(100),
  category: z.string().trim().min(1, "Required").max(50),
  description: z.string().trim().max(255).optional(),
  intervalKm: z.string().optional(),
  intervalMonths: z.string().optional(),
});

const hasInterval = (data: { intervalKm?: string; intervalMonths?: string }) =>
  !!data.intervalKm || !!data.intervalMonths;

const intervalError = {
  message: "At least one interval (km or months) is required",
  path: ["intervalKm"],
};

export const createMaintenanceRuleSchema = ruleFields.refine(hasInterval, intervalError);

// System rules also choose which fuel type they apply to ("" means every fuel type).
export const systemRuleSchema = ruleFields.extend({ fuelType: z.string().optional() }).refine(hasInterval, intervalError);

export type CreateMaintenanceRuleFields = z.infer<typeof createMaintenanceRuleSchema>;
export type SystemRuleFields = z.infer<typeof systemRuleSchema>;
