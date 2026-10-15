import { z } from "zod";
import { optionalUsername } from "@/schemas/auth";

export const profileSchema = z.object({
  username: optionalUsername,
});

export const passwordSchema = z
  .object({
    currentPassword: z.string().min(1, { message: "Required" }),
    newPassword: z.string().min(6, { message: "Password must be at least 6 characters long" }).max(128),
    confirmPassword: z.string(),
  })
  .refine((data) => data.newPassword === data.confirmPassword, {
    message: "Passwords don't match",
    path: ["confirmPassword"],
  })
  .refine((data) => data.newPassword !== data.currentPassword, {
    message: "The new password must be different from the current one",
    path: ["newPassword"],
  });

export type ProfileFields = z.infer<typeof profileSchema>;
export type PasswordFields = z.infer<typeof passwordSchema>;
