import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { CheckCircle2, KeyRound, MessageSquareX, UserRound } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { changePassword, updateProfile } from "@/api/auth";
import { deleteAllConversations } from "@/api/assistant";
import { useAuth } from "@/context/AuthProvider";
import { passwordSchema, profileSchema, type PasswordFields, type ProfileFields } from "@/schemas/account";

const SettingsCard = ({
  icon: Icon,
  title,
  subtitle,
  children,
}: {
  icon: LucideIcon;
  title: string;
  subtitle: string;
  children: ReactNode;
}) => (
  <section className="card">
    <div className="mb-5 flex items-start gap-3">
      <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-500/10 text-brand-400 ring-1 ring-inset ring-brand-500/20">
        <Icon size={18} />
      </span>
      <div>
        <h2 className="font-semibold text-fg">{title}</h2>
        <p className="text-sm text-muted">{subtitle}</p>
      </div>
    </div>
    {children}
  </section>
);

const SuccessMessage = ({ text }: { text: string }) => (
  <p className="flex items-center gap-2 rounded-xl border border-emerald-500/20 bg-emerald-500/10 px-3 py-2 text-sm text-emerald-300">
    <CheckCircle2 size={16} /> {text}
  </p>
);

const ProfileForm = () => {
  const { user, updateUser } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting, isDirty },
  } = useForm<ProfileFields>({
    resolver: zodResolver(profileSchema),
    defaultValues: { username: user?.username ?? "" },
  });

  const onSubmit = async (data: ProfileFields) => {
    setError(null);
    setSaved(false);
    try {
      const updated = await updateProfile(data.username);
      updateUser(updated);
      reset({ username: updated.username ?? "" });
      setSaved(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update profile");
    }
  };

  return (
    <SettingsCard icon={UserRound} title="Profile" subtitle="How you appear across CarCare AI.">
      <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
        {error && <p className="alert-error">{error}</p>}
        {saved && <SuccessMessage text="Profile updated." />}

        <div>
          <label className="label">Username (optional)</label>
          <input {...register("username")} placeholder={user?.email} className="input" />
          {errors.username ? (
            <p className="field-error">{errors.username.message}</p>
          ) : (
            <p className="mt-1 text-xs text-faint">Leave it empty and we'll show your email instead.</p>
          )}
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="label">Email</label>
            <input value={user?.email ?? ""} disabled className="input opacity-60" />
          </div>
          <div>
            <label className="label">Role</label>
            <input value={user?.role ?? ""} disabled className="input capitalize opacity-60" />
          </div>
        </div>

        <div className="flex justify-end">
          <button type="submit" disabled={isSubmitting || !isDirty} className="btn btn-primary">
            {isSubmitting ? "Saving..." : "Save username"}
          </button>
        </div>
      </form>
    </SettingsCard>
  );
};

const PasswordForm = () => {
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<PasswordFields>({
    resolver: zodResolver(passwordSchema),
    defaultValues: { currentPassword: "", newPassword: "", confirmPassword: "" },
  });

  const onSubmit = async (data: PasswordFields) => {
    setError(null);
    setSaved(false);
    try {
      await changePassword(data.currentPassword, data.newPassword);
      reset();
      setSaved(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to change password");
    }
  };

  return (
    <SettingsCard icon={KeyRound} title="Password" subtitle="Use at least 6 characters. You'll stay signed in on this device.">
      <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
        {error && <p className="alert-error">{error}</p>}
        {saved && <SuccessMessage text="Password changed. Use the new one next time you sign in." />}

        <div>
          <label className="label">Current password</label>
          <input type="password" autoComplete="current-password" {...register("currentPassword")} className="input" />
          {errors.currentPassword && <p className="field-error">{errors.currentPassword.message}</p>}
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="label">New password</label>
            <input type="password" autoComplete="new-password" {...register("newPassword")} className="input" />
            {errors.newPassword && <p className="field-error">{errors.newPassword.message}</p>}
          </div>
          <div>
            <label className="label">Confirm new password</label>
            <input type="password" autoComplete="new-password" {...register("confirmPassword")} className="input" />
            {errors.confirmPassword && <p className="field-error">{errors.confirmPassword.message}</p>}
          </div>
        </div>

        <div className="flex justify-end">
          <button type="submit" disabled={isSubmitting} className="btn btn-primary">
            {isSubmitting ? "Saving..." : "Change password"}
          </button>
        </div>
      </form>
    </SettingsCard>
  );
};

const ChatHistoryCard = () => {
  const [deleting, setDeleting] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleDeleteAll = async () => {
    if (!window.confirm("Delete all your AI chats? This can't be undone.")) return;
    setDeleting(true);
    setMessage(null);
    setError(null);
    try {
      const { deleted } = await deleteAllConversations();
      setMessage(deleted === 0 ? "You had no chats to delete." : `Deleted ${deleted} ${deleted === 1 ? "chat" : "chats"}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete your chats");
    } finally {
      setDeleting(false);
    }
  };

  return (
    <SettingsCard icon={MessageSquareX} title="AI chat history" subtitle="What happens to your conversations with the AI assistant.">
      <ul className="mb-5 list-inside list-disc space-y-1.5 text-sm text-fg-soft">
        <li>To answer, your question and your car's details (model, mileage, service history, this year's expenses) are sent to Google Gemini.</li>
        <li>Your chats are stored so you can come back to them, and only you can open them, not even an admin.</li>
        <li>Chats you haven't used for 6 months are deleted automatically.</li>
      </ul>
      {message && <p className="mb-4 flex items-center gap-2 text-sm text-emerald-400"><CheckCircle2 size={16} /> {message}</p>}
      {error && <p className="alert-error mb-4">{error}</p>}
      <button onClick={handleDeleteAll} disabled={deleting} className="btn btn-secondary hover:text-rose-400">
        {deleting ? "Deleting..." : "Delete all my chats"}
      </button>
    </SettingsCard>
  );
};

const SettingsPage = () => (
  <div className="max-w-2xl">
    <div className="mb-6">
      <h1 className="page-title">Settings</h1>
      <p className="page-subtitle">Manage your account.</p>
    </div>
    <div className="space-y-6">
      <ProfileForm />
      <PasswordForm />
      <ChatHistoryCard />
    </div>
  </div>
);

export default SettingsPage;
