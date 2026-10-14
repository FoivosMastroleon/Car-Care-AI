import { Link } from "react-router-dom";
import { Gauge } from "lucide-react";

const Logo = () => (
  <Link to="/" className="flex items-center gap-2.5">
    <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-linear-to-br from-brand-500 to-cyan-400 text-slate-950 shadow-lg shadow-cyan-500/20">
      <Gauge size={20} strokeWidth={2.25} />
    </span>
    <span className="text-lg font-semibold tracking-tight text-fg">
      CarCare <span className="text-brand-400">AI</span>
    </span>
  </Link>
);

export default Logo;
