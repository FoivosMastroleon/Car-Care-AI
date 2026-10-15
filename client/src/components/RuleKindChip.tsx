import { Lock, SlidersHorizontal, User } from "lucide-react";
import { RULE_KIND_LABELS, type RuleKind } from "@/lib/rules";

const STYLES: Record<RuleKind, string> = {
  default: "bg-surface-3 text-muted",
  customized: "bg-amber-500/10 text-amber-300 ring-1 ring-inset ring-amber-500/20",
  custom: "bg-surface-3 text-fg-soft",
};

const TITLES: Record<RuleKind, string> = {
  default: "Default rule from the admin, used for every car with this fuel type",
  customized: "Default rule with intervals changed for this car",
  custom: "A rule you added for this car",
};

const ICONS = { default: Lock, customized: SlidersHorizontal, custom: User };

const RuleKindChip = ({ kind }: { kind: RuleKind }) => {
  const Icon = ICONS[kind];
  return (
    <span className={`chip shrink-0 ${STYLES[kind]}`} title={TITLES[kind]}>
      <Icon size={11} /> {RULE_KIND_LABELS[kind]}
    </span>
  );
};

export default RuleKindChip;
