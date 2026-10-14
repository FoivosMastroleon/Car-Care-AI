import { LoaderCircle } from "lucide-react";

const Spinner = ({ label = "Loading..." }: { label?: string }) => (
  <div className="flex items-center gap-2 py-6 text-sm text-muted">
    <LoaderCircle size={16} className="animate-spin text-brand-400" />
    {label}
  </div>
);

export default Spinner;
