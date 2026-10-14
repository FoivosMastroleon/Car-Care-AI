import { z } from "zod";

export const createMaintenanceRecordSchema = z.object({
  ruleId: z.string().optional(),
  title: z.string().trim().min(1, "Required").max(100),
  description: z.string().trim().max(255).optional(),
  serviceDate: z.string().min(1, "Required"),
  mileageAtService: z.coerce.number().int().min(0),
  cost: z
    .string()
    .trim()
    .regex(/^(\d+(\.\d{1,2})?)?$/, "Use a number with up to 2 decimals")
    .optional(),
  workshop: z.string().trim().max(100).optional(),
  notes: z.string().trim().max(500).optional(),
});

export type CreateMaintenanceRecordFields = z.infer<typeof createMaintenanceRecordSchema>;
