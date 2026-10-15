import { z } from "zod";

export const loginSchema = z.object({
  email: z.string().email({ message: "Invalid email address" }),
  password: z.string().min(6, { message: "Password must be at least 6 characters long" }),
});

// Empty means no username; the app then shows the email instead.
export const optionalUsername = z
  .string()
  .trim()
  .refine((value) => value === "" || (value.length >= 2 && value.length <= 50), {
    message: "Username must be 2 to 50 characters long",
  });

// Signing up needs only an email and a password; a username can be added in the setup guide or Settings.
export const registerSchema = z.object({
  email: z.string().email({ message: "Invalid email address" }),
  password: z.string().min(6, { message: "Password must be at least 6 characters long" }).max(128),
});

export const adminCreateUserSchema = registerSchema.extend({
  username: optionalUsername,
  role: z.enum(["owner", "mechanic", "admin"]),
});

export type LoginFields = z.infer<typeof loginSchema>;
export type RegisterFields = z.infer<typeof registerSchema>;
export type AdminCreateUserFields = z.infer<typeof adminCreateUserSchema>;
