import { z } from "zod";

export const EXPENSE_CATEGORIES = [
  "fuel",
  "maintenance",
  "insurance",
  "tax",
  "tolls",
  "parking",
  "inspection",
  "washing",
  "parts",
  "fines",
  "roadside_assistance",
  "other",
] as const;

export const createExpenseSchema = z.object({
  category: z.enum(EXPENSE_CATEGORIES),
  amount: z
    .string()
    .trim()
    .regex(/^\d+(\.\d{1,2})?$/, "Use a number with up to 2 decimals")
    .refine((value) => Number(value) > 0, "Must be greater than 0"),
  date: z.string().min(1, "Required"),
  description: z.string().trim().max(200).optional(),
  maintenanceRecordId: z.string().optional(),
});

export type CreateExpenseFields = z.infer<typeof createExpenseSchema>;
