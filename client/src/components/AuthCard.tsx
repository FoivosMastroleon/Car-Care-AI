import type { ReactNode } from "react";
import Logo from "@/components/Logo";

type Props = {
  title: string;
  subtitle: string;
  children: ReactNode;
  footer: ReactNode;
};

const AuthCard = ({ title, subtitle, children, footer }: Props) => (
  <div className="flex min-h-screen items-center justify-center px-4 py-10">
    <div className="w-full max-w-sm">
      <div className="mb-8 flex justify-center">
        <Logo />
      </div>
      <div className="card p-7 shadow-2xl shadow-black/40">
        <h1 className="text-xl font-semibold text-fg">{title}</h1>
        <p className="mt-1 mb-6 text-sm text-muted">{subtitle}</p>
        {children}
      </div>
      <p className="mt-6 text-center text-sm text-muted">{footer}</p>
    </div>
  </div>
);

export default AuthCard;
