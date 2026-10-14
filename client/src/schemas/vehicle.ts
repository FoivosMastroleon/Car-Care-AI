import { z } from "zod";

export const FUEL_TYPES = ["petrol", "diesel", "hybrid", "electric", "lpg"] as const;

export const createVehicleSchema = z.object({
  make: z.string().trim().min(1, "Required"),
  model: z.string().trim().min(1, "Required"),
  year: z.coerce.number().int().min(1900).max(new Date().getFullYear() + 1),
  licensePlate: z.string().trim().min(1, "Required").max(20),
  vin: z.string().trim().length(17, "VIN must be 17 characters"),
  mileage: z.coerce.number().int().min(0),
  color: z.string().trim().max(50).optional(),
  fuelType: z.enum(FUEL_TYPES),
});


export type CreateVehicleFields = z.infer<typeof createVehicleSchema>;
