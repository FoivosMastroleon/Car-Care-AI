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

// System rules also choose which fuel types they apply to; none ticked means every fuel type.
// The form always starts with fuelTypes: [], so the checkbox group gives back an array.
export const systemRuleSchema = ruleFields.extend({ fuelTypes: z.array(z.string()) }).refine(hasInterval, intervalError);

export type CreateMaintenanceRuleFields = z.infer<typeof createMaintenanceRuleSchema>;
export type SystemRuleFields = z.infer<typeof systemRuleSchema>;
