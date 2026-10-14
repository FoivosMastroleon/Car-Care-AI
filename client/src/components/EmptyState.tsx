import type { ReactNode } from "react";
import type { LucideIcon } from "lucide-react";

type Props = {
  icon: LucideIcon;
  title: string;
  text?: string;
  action?: ReactNode;
};

const EmptyState = ({ icon: Icon, title, text, action }: Props) => (
  <div className="card flex flex-col items-center justify-center gap-3 border-dashed py-12 text-center">
    <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-500/10 text-brand-400 ring-1 ring-inset ring-brand-500/20">
      <Icon size={22} />
    </span>
    <div>
      <p className="font-medium text-fg">{title}</p>
      {text && <p className="mx-auto mt-1 max-w-sm text-sm text-muted">{text}</p>}
    </div>
    {action}
  </div>
);

export default EmptyState;
