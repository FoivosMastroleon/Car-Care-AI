import { useEffect, useState } from "react";
import { Search, Users } from "lucide-react";
import { getAllUsers, updateUserRole } from "@/api/admin";
import { useAuth } from "@/context/AuthProvider";
import type { User, UserRole } from "@/types";
import EmptyState from "@/components/EmptyState";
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
          <p className="page-subtitle">{users.length} registered accounts. Change roles from here.</p>
        </div>
        <div className="relative w-full sm:w-72">
          <Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-faint" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by name or email"
            className="input pl-9"
          />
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
    </div>
  );
};

export default AdminUsersPage;
