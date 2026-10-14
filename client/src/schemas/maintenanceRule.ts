import { z } from "zod";

export const createMaintenanceRuleSchema = z
  .object({
    ruleName: z.string().trim().min(1, "Required").max(100),
    category: z.string().trim().min(1, "Required").max(50),
    description: z.string().trim().max(255).optional(),
    intervalKm: z.string().optional(),
    intervalMonths: z.string().optional(),
  })
  .refine((data) => !!data.intervalKm || !!data.intervalMonths, {
    message: "At least one interval (km or months) is required",
    path: ["intervalKm"],
  });

export type CreateMaintenanceRuleFields = z.infer<typeof createMaintenanceRuleSchema>;
