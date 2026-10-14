import type { ReactNode } from "react";

const SectionHeader = ({ title, subtitle, action }: { title: string; subtitle?: ReactNode; action?: ReactNode }) => (
  <div className="mb-4 flex items-end justify-between gap-4">
    <div>
      <h2 className="text-lg font-semibold text-fg">{title}</h2>
      {subtitle && <p className="text-sm text-muted">{subtitle}</p>}
    </div>
    {action}
  </div>
);

export default SectionHeader;
