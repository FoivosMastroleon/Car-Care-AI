import { useState } from "react";
import type { FormEvent } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useNavigate } from "react-router-dom";
import { AlertTriangle, Car, CheckCircle2, History } from "lucide-react";
import { createVehicle } from "@/api/vehicles";
import { getMaintenanceRules } from "@/api/maintenanceRules";
import { createMaintenanceRecord } from "@/api/maintenanceRecords";
import { useAuth } from "@/context/AuthProvider";
import { createVehicleSchema, type CreateVehicleFields } from "@/schemas/vehicle";
import type { Vehicle, VehicleMaintenanceRule } from "@/types";
import { formatInterval } from "@/lib/rules";
import VehicleFormFields from "@/components/VehicleFormFields";

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const SETUP_NOTE = "Approximate date, entered during setup";

type Step = "vehicle" | "history" | "done";

const STEPS: { key: Step; label: string; icon: typeof Car }[] = [
  { key: "vehicle", label: "Your car", icon: Car },
  { key: "history", label: "Last service", icon: History },
  { key: "done", label: "Ready", icon: CheckCircle2 },
];

const Stepper = ({ current }: { current: Step }) => {
  const currentIndex = STEPS.findIndex((step) => step.key === current);
  return (
    <ol className="mb-8 flex items-center gap-2">
      {STEPS.map((step, index) => {
        const Icon = step.icon;
        const state = index < currentIndex ? "done" : index === currentIndex ? "current" : "next";
        return (
          <li key={step.key} className="flex flex-1 items-center gap-2">
            <span
              className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-xs ${
                state === "next"
                  ? "bg-surface-3 text-faint"
                  : "bg-brand-500/15 text-brand-300 ring-1 ring-inset ring-brand-500/30"
              }`}
            >
              <Icon size={15} />
            </span>
            <span className={`hidden text-sm sm:inline ${state === "next" ? "text-faint" : "text-fg-soft"}`}>{step.label}</span>
            {index < STEPS.length - 1 && <span className="h-px flex-1 bg-line" />}
          </li>
        );
      })}
    </ol>
  );
};

const WelcomePage = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [step, setStep] = useState<Step>("vehicle");
  const [vehicle, setVehicle] = useState<Vehicle | null>(null);
  const [rules, setRules] = useState<VehicleMaintenanceRule[]>([]);
  const [error, setError] = useState<string | null>(null);

  // Last service: one approximate date and mileage, plus which jobs were done then.
  const now = new Date();
  const [month, setMonth] = useState(now.getMonth());
  const [year, setYear] = useState(now.getFullYear());
  const [mileage, setMileage] = useState("");
  const [dontKnow, setDontKnow] = useState(false);
  const [doneRuleIds, setDoneRuleIds] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<CreateVehicleFields>({
    resolver: zodResolver(createVehicleSchema),
    defaultValues: { fuelType: "petrol" },
  });

  const skipToDashboard = () => navigate("/", { replace: true });

  const onVehicleSubmit = async (data: CreateVehicleFields) => {
    setError(null);
    try {
      const created = await createVehicle(data);
      setVehicle(created);
      // Only default rules: a brand-new car has no rules of its own yet.
      const vehicleRules = await getMaintenanceRules(created.id);
      setRules(vehicleRules.filter((rule) => rule.scope === "system"));
      setStep("history");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add vehicle");
    }
  };

  const toggleRule = (ruleId: string) =>
    setDoneRuleIds((current) => (current.includes(ruleId) ? current.filter((id) => id !== ruleId) : [...current, ruleId]));

  const onHistorySubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!vehicle) return;
    setError(null);

    if (!dontKnow && doneRuleIds.length > 0) {
      const km = Number(mileage);
      if (!mileage.trim() || !Number.isInteger(km) || km < 0) {
        setError("Enter the approximate mileage at that service.");
        return;
      }
      if (km > vehicle.mileage) {
        setError(`That's more than the car's current mileage (${vehicle.mileage.toLocaleString()} km).`);
        return;
      }
      if (year > now.getFullYear() || (year === now.getFullYear() && month > now.getMonth())) {
        setError("The last service can't be in the future.");
        return;
      }

      setSaving(true);
      try {
        // The first of the month stands in for "some time that month"; the note says so.
        const serviceDate = `${year}-${String(month + 1).padStart(2, "0")}-01`;
        for (const rule of rules.filter((r) => doneRuleIds.includes(r.id))) {
          await createMaintenanceRecord(vehicle.id, {
            ruleId: rule.id,
            title: rule.ruleName,
            description: null,
            serviceDate,
            mileageAtService: km,
            cost: null,
            workshop: null,
            notes: SETUP_NOTE,
          });
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to save the service history");
        return;
      } finally {
        setSaving(false);
      }
    }
    setStep("done");
  };

  const unknownRules = dontKnow ? rules : rules.filter((rule) => !doneRuleIds.includes(rule.id));
  const years = Array.from({ length: 15 }, (_, i) => now.getFullYear() - i);

  return (
    <div className="mx-auto max-w-2xl">
      <div className="mb-6">
        <h1 className="page-title">Welcome{user ? `, ${user.username}` : ""}</h1>
        <p className="page-subtitle">Two quick steps and CarCare can tell you what your car needs and when.</p>
      </div>

      <Stepper current={step} />

      {error && <p className="alert-error mb-4">{error}</p>}

      {step === "vehicle" && (
        <div className="card">
          <h2 className="mb-1 text-lg font-semibold text-fg">Add your car</h2>
          <p className="mb-5 text-sm text-muted">You can add more cars, a photo and the VIN later.</p>
          <form onSubmit={handleSubmit(onVehicleSubmit)} className="flex flex-col gap-4">
            <VehicleFormFields register={register} errors={errors} />
            <div className="mt-2 flex flex-col-reverse gap-2 sm:flex-row sm:justify-between">
              <button type="button" onClick={skipToDashboard} className="btn btn-ghost">
                Skip for now
              </button>
              <button type="submit" disabled={isSubmitting} className="btn btn-primary">
                {isSubmitting ? "Adding..." : "Continue"}
              </button>
            </div>
          </form>
        </div>
      )}

      {step === "history" && vehicle && (
        <form onSubmit={onHistorySubmit} className="card flex flex-col gap-5">
          <div>
            <h2 className="mb-1 text-lg font-semibold text-fg">When was the last service?</h2>
            <p className="text-sm text-muted">Roughly is fine. This is what we count from to tell you when each job is due.</p>
          </div>

          <div className={`grid grid-cols-1 gap-4 sm:grid-cols-3 ${dontKnow ? "opacity-40" : ""}`}>
            <div>
              <label className="label">Month</label>
              <select value={month} onChange={(e) => setMonth(Number(e.target.value))} disabled={dontKnow} className="input">
                {MONTHS.map((name, index) => (
                  <option key={name} value={index}>
                    {name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Year</label>
              <select value={year} onChange={(e) => setYear(Number(e.target.value))} disabled={dontKnow} className="input">
                {years.map((y) => (
                  <option key={y} value={y}>
                    {y}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">At about (km)</label>
              <input
                type="number"
                min={0}
                value={mileage}
                onChange={(e) => setMileage(e.target.value)}
                disabled={dontKnow}
                placeholder={String(vehicle.mileage)}
                className="input"
              />
            </div>
          </div>

          <label className="flex items-center gap-2 text-sm text-fg-soft">
            <input type="checkbox" checked={dontKnow} onChange={(e) => setDontKnow(e.target.checked)} />
            I don't know when the last service was
          </label>

          {!dontKnow && rules.length > 0 && (
            <div>
              <p className="label">What was done at that service?</p>
              <p className="mb-2 text-xs text-faint">Only tick what you're sure about. Anything left unticked is marked as unknown.</p>
              <div className="space-y-2">
                {rules.map((rule) => (
                  <label
                    key={rule.id}
                    className="flex cursor-pointer items-center gap-3 rounded-xl bg-surface-2 px-3 py-2.5 text-sm transition-colors hover:bg-surface-3"
                  >
                    <input type="checkbox" checked={doneRuleIds.includes(rule.id)} onChange={() => toggleRule(rule.id)} />
                    <span className="flex-1 text-fg">{rule.ruleName}</span>
                    <span className="text-xs text-faint">{formatInterval(rule.intervalKm, rule.intervalMonths)}</span>
                  </label>
                ))}
              </div>
            </div>
          )}

          {rules.length === 0 && (
            <p className="text-sm text-muted">There are no default maintenance rules yet, so there's nothing to fill in here.</p>
          )}

          <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-between">
            <button type="button" onClick={() => setStep("done")} className="btn btn-ghost">
              Skip for now
            </button>
            <button type="submit" disabled={saving} className="btn btn-primary">
              {saving ? "Saving..." : "Continue"}
            </button>
          </div>
        </form>
      )}

      {step === "done" && (
        <div className="card flex flex-col gap-5">
          {vehicle ? (
            <>
              <div className="flex items-center gap-3">
                <CheckCircle2 size={22} className="text-emerald-400" />
                <h2 className="text-lg font-semibold text-fg">
                  Your {vehicle.make} {vehicle.model} is set up
                </h2>
              </div>

              {unknownRules.length > 0 ? (
                <div className="rounded-xl bg-amber-500/10 p-4 ring-1 ring-inset ring-amber-500/25">
                  <p className="flex items-center gap-2 font-medium text-amber-300">
                    <AlertTriangle size={16} /> We don't know when these were last done
                  </p>
                  <ul className="mt-2 list-inside list-disc text-sm text-fg-soft">
                    {unknownRules.map((rule) => (
                      <li key={rule.id}>{rule.ruleName}</li>
                    ))}
                  </ul>
                  <p className="mt-3 text-sm text-fg-soft">
                    Check them as soon as you can, in the service book or at a garage, and log them in Service history.
                    Until then we can't tell you when they're due, so they'll stay in "Needs attention" on your dashboard.
                  </p>
                </div>
              ) : (
                <p className="text-sm text-muted">We know when every job was last done, so the countdowns are already running.</p>
              )}

              <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-between">
                <button onClick={skipToDashboard} className="btn btn-ghost">
                  Go to dashboard
                </button>
                <button onClick={() => navigate(`/vehicles/${vehicle.id}`, { replace: true })} className="btn btn-primary">
                  Open my car
                </button>
              </div>
            </>
          ) : null}
        </div>
      )}
    </div>
  );
};

export default WelcomePage;
