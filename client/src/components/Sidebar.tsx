import { useEffect, useState } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  Car,
  CarFront,
  LayoutDashboard,
  ListChecks,
  LogOut,
  Menu,
  Settings,
  ShieldCheck,
  Sparkles,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "@/context/AuthProvider";
import Logo from "@/components/Logo";
import { displayName, initial } from "@/lib/user";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/vehicles", label: "Vehicles", icon: Car, end: false },
  { to: "/assistant", label: "AI Assistant", icon: Sparkles, end: false },
];

const ADMIN_ITEMS = [
  { to: "/admin", label: "Overview", icon: ShieldCheck, end: true },
  { to: "/admin/users", label: "Users", icon: Users, end: false },
  { to: "/admin/rules", label: "System rules", icon: ListChecks, end: false },
  { to: "/admin/vehicles", label: "All vehicles", icon: CarFront, end: false },
];

const linkClass = ({ isActive }: { isActive: boolean }) =>
  `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors ${
    isActive
      ? "bg-brand-500/10 text-brand-300 ring-1 ring-inset ring-brand-500/20"
      : "text-muted hover:bg-surface-2 hover:text-fg"
  }`;

const Sidebar = () => {
  const { user, logoutUser } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [open, setOpen] = useState(false);

  useEffect(() => {
    setOpen(false);
  }, [location.pathname]);

  const handleLogout = async () => {
    await logoutUser();
    navigate("/login");
  };

  const content = (
    <div className="flex h-full flex-col">
      <div className="px-5 py-5">
        <Logo />
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3">
        {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
          <NavLink key={to} to={to} end={end} className={linkClass}>
            <Icon size={18} />
            {label}
          </NavLink>
        ))}

        {user?.role === "admin" && (
          <>
            <p className="px-3 pb-1 pt-6 text-[11px] font-semibold uppercase tracking-wide text-faint">Admin</p>
            {ADMIN_ITEMS.map(({ to, label, icon: Icon, end }) => (
              <NavLink key={to} to={to} end={end} className={linkClass}>
                <Icon size={18} />
                {label}
              </NavLink>
            ))}
          </>
        )}
      </nav>

      <div className="border-t border-line p-3">
        <div className="flex items-center gap-1">
          <NavLink
            to="/settings"
            title="Account settings"
            className={({ isActive }) =>
              `flex min-w-0 flex-1 items-center gap-3 rounded-xl px-2 py-2 transition-colors ${
                isActive ? "bg-surface-2" : "hover:bg-surface-2"
              }`
            }
          >
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-linear-to-br from-brand-500 to-cyan-400 text-sm font-semibold text-slate-950">
              {user && initial(user)}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium text-fg">{user && displayName(user)}</p>
              <p className="flex items-center gap-1 truncate text-xs text-muted">
                <Settings size={11} /> Settings
              </p>
            </div>
          </NavLink>
          <button onClick={handleLogout} className="icon-btn" aria-label="Log out" title="Log out">
            <LogOut size={18} />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <>
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 border-r border-line bg-surface lg:block">
        {content}
      </aside>

      <div className="sticky top-0 z-30 flex items-center justify-between border-b border-line bg-surface/90 px-4 py-3 backdrop-blur lg:hidden">
        <Logo />
        <button onClick={() => setOpen(true)} className="icon-btn" aria-label="Open menu">
          <Menu size={20} />
        </button>
      </div>

      {open && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={() => setOpen(false)} />
          <aside className="absolute inset-y-0 left-0 w-72 border-r border-line bg-surface shadow-2xl">
            <button
              onClick={() => setOpen(false)}
              className="icon-btn absolute right-3 top-5"
              aria-label="Close menu"
            >
              <X size={20} />
            </button>
            {content}
          </aside>
        </div>
      )}
    </>
  );
};

export default Sidebar;
