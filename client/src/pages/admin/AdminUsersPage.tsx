import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Search, UserPlus, Users } from "lucide-react";
import { createUser, getAllUsers, updateUserRole } from "@/api/admin";
import { useAuth } from "@/context/AuthProvider";
import { adminCreateUserSchema, type AdminCreateUserFields } from "@/schemas/auth";
import type { User, UserRole } from "@/types";
import EmptyState from "@/components/EmptyState";
import Modal from "@/components/Modal";
import Spinner from "@/components/Spinner";

const ROLES: UserRole[] = ["owner", "mechanic", "admin"];

const ROLE_STYLES: Record<UserRole, string> = {
  owner: "text-brand-300",
  mechanic: "text-amber-300",
  admin: "text-fuchsia-300",
};

const AdminUsersPage = () => {
  const { user: currentUser } = useAuth();
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [savingId, setSavingId] = useState<string | null>(null);
  const [showAddModal, setShowAddModal] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<AdminCreateUserFields>({
    resolver: zodResolver(adminCreateUserSchema),
  });

  const openAddModal = () => {
    setFormError(null);
    reset({ username: "", email: "", password: "", role: "owner" });
    setShowAddModal(true);
  };

  const onCreate = async (data: AdminCreateUserFields) => {
    setFormError(null);
    try {
      const created = await createUser(data);
      setUsers((current) => [created, ...current]);
      setShowAddModal(false);
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Failed to create user");
    }
  };

  useEffect(() => {
    getAllUsers()
      .then(setUsers)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load users"))
      .finally(() => setLoading(false));
  }, []);

  const handleRoleChange = async (user: User, role: UserRole) => {
    if (!window.confirm(`Change ${user.username}'s role from ${user.role} to ${role}?`)) return;
    setError(null);
    setSavingId(user.id);
    try {
      const updated = await updateUserRole(user.id, role);
      setUsers((current) => current.map((u) => (u.id === updated.id ? updated : u)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to change role");
    } finally {
      setSavingId(null);
    }
  };

  const query = search.trim().toLowerCase();
  const visible = users.filter(
    (u) => !query || u.username.toLowerCase().includes(query) || u.email.toLowerCase().includes(query)
  );

  return (
    <div>
      <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="page-title">Users</h1>
          <p className="page-subtitle">{users.length} registered accounts. Add users and change roles from here.</p>
        </div>
        <div className="flex w-full gap-2 sm:w-auto">
          <div className="relative flex-1 sm:w-72">
            <Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-faint" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by name or email"
              className="input pl-9"
            />
          </div>
          <button onClick={openAddModal} className="btn btn-primary">
            <UserPlus size={16} /> Add user
          </button>
        </div>
      </div>

      {error && <p className="alert-error mb-4">{error}</p>}

      {loading ? (
        <Spinner />
      ) : visible.length === 0 ? (
        <EmptyState icon={Users} title="No users found" text={query ? "Try a different search." : undefined} />
      ) : (
        <div className="card overflow-x-auto p-0">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-line text-left text-xs uppercase tracking-wide text-muted">
                <th className="px-5 py-3 font-medium">User</th>
                <th className="px-5 py-3 font-medium">Joined</th>
                <th className="px-5 py-3 font-medium">Role</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {visible.map((user) => {
                const isSelf = user.id === currentUser?.id;
                return (
                  <tr key={user.id} className="transition-colors hover:bg-surface-2">
                    <td className="px-5 py-3">
                      <div className="flex items-center gap-3">
                        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-surface-3 text-xs font-semibold text-fg-soft">
                          {user.username.charAt(0).toUpperCase()}
                        </span>
                        <div className="min-w-0">
                          <p className="truncate font-medium text-fg">
                            {user.username} {isSelf && <span className="text-xs font-normal text-muted">(you)</span>}
                          </p>
                          <p className="truncate text-xs text-muted">{user.email}</p>
                        </div>
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-5 py-3 text-muted">
                      {new Date(user.createdAt).toLocaleDateString()}
                    </td>
                    <td className="px-5 py-3">
                      <select
                        value={user.role}
                        disabled={isSelf || savingId === user.id}
                        title={isSelf ? "You can't change your own role" : undefined}
                        onChange={(e) => handleRoleChange(user, e.target.value as UserRole)}
                        className={`input w-36 py-1.5 capitalize disabled:opacity-60 ${ROLE_STYLES[user.role]}`}
                      >
                        {ROLES.map((role) => (
                          <option key={role} value={role}>
                            {role}
                          </option>
                        ))}
                      </select>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {showAddModal && (
        <Modal title="Add user" onClose={() => setShowAddModal(false)}>
          {formError && <p className="alert-error mb-4">{formError}</p>}
          <form onSubmit={handleSubmit(onCreate)} className="flex flex-col gap-4">
            <div>
              <label className="label">Username</label>
              <input {...register("username")} placeholder="johndoe" className="input" />
              {errors.username && <p className="field-error">{errors.username.message}</p>}
            </div>

            <div>
              <label className="label">Email</label>
              <input type="email" {...register("email")} placeholder="john@example.com" className="input" />
              {errors.email && <p className="field-error">{errors.email.message}</p>}
            </div>

            <div>
              <label className="label">Temporary password</label>
              <input type="text" {...register("password")} autoComplete="off" className="input font-mono" />
              {errors.password ? (
                <p className="field-error">{errors.password.message}</p>
              ) : (
                <p className="mt-1 text-xs text-faint">Share it with the user so they can sign in.</p>
              )}
            </div>

            <div>
              <label className="label">Role</label>
              <select {...register("role")} className="input capitalize">
                {ROLES.map((role) => (
                  <option key={role} value={role}>
                    {role}
                  </option>
                ))}
              </select>
            </div>

            <button type="submit" disabled={isSubmitting} className="btn btn-primary mt-2 w-full py-2.5">
              {isSubmitting ? "Creating..." : "Create user"}
            </button>
          </form>
        </Modal>
      )}
    </div>
  );
};

export default AdminUsersPage;
