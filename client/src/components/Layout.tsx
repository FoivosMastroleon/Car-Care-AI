import { Suspense } from "react";
import { Outlet } from "react-router-dom";
import Sidebar from "@/components/Sidebar";
import Spinner from "@/components/Spinner";
import { useAuth } from "@/context/AuthProvider";

type Props = {
  // Full-screen pages without the sidebar, like the setup guide.
  bare?: boolean;
};

const Layout = ({ bare = false }: Props) => {
  const { isAuthenticated, isLoading } = useAuth();

  // Wait for the session check, otherwise a logged-in user is sent to /login on every reload.
  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Spinner />
      </div>
    );
  }

  if (!isAuthenticated || bare) {
    return (
      <div className="relative min-h-screen overflow-hidden">
        <div className="pointer-events-none absolute -top-40 left-1/2 h-[32rem] w-[48rem] -translate-x-1/2 rounded-full bg-brand-500/15 blur-3xl" />
        <div className="pointer-events-none absolute bottom-0 right-0 h-80 w-80 rounded-full bg-cyan-400/10 blur-3xl" />
        <main className="relative">
          <Suspense fallback={<Spinner />}>
            <Outlet />
          </Suspense>
        </main>
      </div>
    );
  }

  return (
    <div className="min-h-screen lg:pl-64">
      <Sidebar />
      <main className="mx-auto w-full max-w-6xl px-4 py-6 sm:px-6 lg:px-10 lg:py-8">
        {/* While a lazy page downloads, only the content area shows a spinner; the sidebar stays. */}
        <Suspense fallback={<Spinner />}>
          <Outlet />
        </Suspense>
      </main>
    </div>
  );
};

export default Layout;
