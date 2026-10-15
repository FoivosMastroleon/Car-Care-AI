import { useState } from "react";
import type { ReactNode } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useNavigate } from "react-router-dom";
import { AlertTriangle, ArrowLeft, Car, CheckCircle2, Sparkles } from "lucide-react";
import { createVehicle, updateVehicle } from "@/api/vehicles";
import { updateProfile } from "@/api/auth";
import { getMaintenanceRules } from "@/api/maintenanceRules";
import { createMaintenanceRecord, deleteMaintenanceRecord } from "@/api/maintenanceRecords";
import { useAuth } from "@/context/AuthProvider";
import { createVehicleSchema, FUEL_TYPES, type CreateVehicleFields } from "@/schemas/vehicle";
import type { Vehicle, VehicleMaintenanceRule } from "@/types";
import { formatInterval } from "@/lib/rules";
import Logo from "@/components/Logo";

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const SETUP_NOTE = "Approximate date, entered during setup";

// One question per screen. The progress bar counts every screen after the welcome.
type Step = "welcome" | "profile" | "car" | "details" | "lastService" | "whatDone" | "done";
const PROGRESS_STEPS: Step[] = ["profile", "car", "details", "lastService", "whatDone", "done"];

type ScreenProps = {
  step: Step;
  title: string;
  subtitle?: string;
  children?: ReactNode;
  // Buttons on the right of the footer; Back, when there is a previous screen, sits on the left.
  actions: ReactNode;
  onBack?: () => void;
};

const Screen = ({ step, title, subtitle, children, actions, onBack }: ScreenProps) => {
  const progress = PROGRESS_STEPS.indexOf(step) + 1;
  return (
    <div className="card relative overflow-hidden p-7 shadow-2xl shadow-black/40 sm:p-10">
      {progress > 0 && (
        <div className="absolute inset-x-0 top-0 h-1 bg-surface-3">
          <div
            className="h-full bg-linear-to-r from-brand-500 to-cyan-400 transition-all duration-500"
            style={{ width: `${(progress / PROGRESS_STEPS.length) * 100}%` }}
          />
        </div>
      )}

      {/* The key makes React remount the content, so every new screen plays the slide-in. */}
      <div key={step} className="animate-step-in">
        <div className="mb-8">
          <Logo />
        </div>
        <h1 className="text-2xl font-semibold tracking-tight text-fg">{title}</h1>
        {subtitle && <p className="mt-2 text-sm leading-relaxed text-muted">{subtitle}</p>}
        {children && <div className="mt-7">{children}</div>}
        <div className="mt-10 flex flex-wrap items-center justify-between gap-3">
          {onBack ? (
            <button onClick={onBack} className="btn btn-ghost -ml-2">
              <ArrowLeft size={16} /> Back
            </button>
          ) : (
            <span />
          )}
          <div className="flex items-center gap-2">{actions}</div>
        </div>
      </div>
    </div>
  );
};

const WelcomePage = () => {
  const navigate = useNavigate();
  const { user, updateUser } = useAuth();
  const [step, setStep] = useState<Step>("welcome");
  const [vehicle, setVehicle] = useState<Vehicle | null>(null);
  const [rules, setRules] = useState<VehicleMaintenanceRule[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [username, setUsername] = useState(user?.username ?? "");
  const [savingProfile, setSavingProfile] = useState(false);

  const now = new Date();
  const [month, setMonth] = useState(now.getMonth());
  const [year, setYear] = useState(now.getFullYear());
  const [mileage, setMileage] = useState("");
  const [dontKnow, setDontKnow] = useState(false);
  const [doneRuleIds, setDoneRuleIds] = useState<string[]>([]);
  // Records this guide created, so going back and changing an answer replaces them instead of adding more.
  const [createdRecordIds, setCreatedRecordIds] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);

  const {
    register,
    handleSubmit,
    trigger,
    formState: { errors, isSubmitting },
  } = useForm<CreateVehicleFields>({
    resolver: zodResolver(createVehicleSchema),
    defaultValues: { fuelType: "petrol" },
  });

  const goTo = (next: Step) => {
    setError(null);
    setStep(next);
  };
  const finishLater = () => navigate("/", { replace: true });

  const onProfileNext = async () => {
    const value = username.trim();
    if (value !== "" && (value.length < 2 || value.length > 50)) {
      setError("A username needs 2 to 50 characters, or leave it empty.");
      return;
    }
    if (value !== (user?.username ?? "")) {
      setSavingProfile(true);
      setError(null);
      try {
        updateUser(await updateProfile(value));
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to save your username");
        return;
      } finally {
        setSavingProfile(false);
      }
    }
    goTo("car");
  };

  // The car screen checks only its own fields; the rest are checked on the next screen.
  const onCarNext = async () => {
    if (await trigger(["make", "model", "year", "fuelType"])) goTo("details");
  };

  const onVehicleSubmit = async (data: CreateVehicleFields) => {
    setError(null);
    try {
      // After Back the car already exists, so update it instead of creating a second one.
      const saved = vehicle ? await updateVehicle(vehicle.id, data) : await createVehicle(data);
      setVehicle(saved);
      // Only default rules: a brand-new car has no rules of its own yet. A changed fuel type changes the list.
      const vehicleRules = (await getMaintenanceRules(saved.id)).filter((rule) => rule.scope === "system");
      setRules(vehicleRules);
      setDoneRuleIds((current) => current.filter((id) => vehicleRules.some((rule) => rule.id === id)));
      goTo("lastService");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add vehicle");
    }
  };

  const onLastServiceNext = () => {
    if (!vehicle) return;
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
    setDontKnow(false);
    goTo(rules.length > 0 ? "whatDone" : "done");
  };

  const removeCreatedRecords = async () => {
    for (const id of createdRecordIds) {
      await deleteMaintenanceRecord(id);
    }
    setCreatedRecordIds([]);
  };

  const onDontRemember = async () => {
    setSaving(true);
    try {
      await removeCreatedRecords();
      setDontKnow(true);
      goTo("done");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update the service history");
    } finally {
      setSaving(false);
    }
  };

  const toggleRule = (ruleId: string) =>
    setDoneRuleIds((current) => (current.includes(ruleId) ? current.filter((id) => id !== ruleId) : [...current, ruleId]));

  const onWhatDoneNext = async () => {
    if (!vehicle) return;
    setSaving(true);
    setError(null);
    try {
      // The first of the month stands in for "some time that month"; the note says so.
      const serviceDate = `${year}-${String(month + 1).padStart(2, "0")}-01`;
      await removeCreatedRecords();
      const created: string[] = [];
      for (const rule of rules.filter((r) => doneRuleIds.includes(r.id))) {
        const record = await createMaintenanceRecord(vehicle.id, {
          ruleId: rule.id,
          title: rule.ruleName,
          description: null,
          serviceDate,
          mileageAtService: Number(mileage),
          cost: null,
          workshop: null,
          notes: SETUP_NOTE,
        });
        created.push(record.id);
      }
      setCreatedRecordIds(created);
      setDontKnow(false);
      goTo("done");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save the service history");
    } finally {
      setSaving(false);
    }
  };

  const unknownRules = dontKnow ? rules : rules.filter((rule) => !doneRuleIds.includes(rule.id));
  const backFromDone = () => goTo(!dontKnow && rules.length > 0 ? "whatDone" : "lastService");
  const years = Array.from({ length: 15 }, (_, i) => now.getFullYear() - i);
  const errorBox = error && <p className="alert-error mb-5">{error}</p>;

  return (
    <div className="flex min-h-screen items-center justify-center px-4 py-10">
      <div className="w-full max-w-md">
        {step === "welcome" && (
          <Screen
            step={step}
            title={`Welcome to CarCare${user?.username ? `, ${user.username}` : ""}`}
            subtitle="Let's set up your first car. It takes about a minute, and then we can tell you what it needs and when."
            actions={
              <>
                <button onClick={finishLater} className="btn btn-ghost">
                  Not now
                </button>
                <button onClick={() => goTo("profile")} className="btn btn-primary px-6">
                  Get started
                </button>
              </>
            }
          >
            <div className="flex items-center gap-4 rounded-2xl bg-surface-2 p-4">
              <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-brand-500/15 text-brand-300">
                <Sparkles size={22} />
              </span>
              <p className="text-sm text-fg-soft">
                Service reminders, running costs and an AI mechanic that knows your car's history.
              </p>
            </div>
          </Screen>
        )}

        {step === "profile" && (
          <Screen
            step={step}
            title="What should we call you?"
            subtitle="This is the name you'll see around CarCare. It's optional: leave it empty and we'll use your email."
            onBack={() => goTo("welcome")}
            actions={
              <>
                <button onClick={() => goTo("car")} className="btn btn-ghost">
                  Skip
                </button>
                <button onClick={onProfileNext} disabled={savingProfile} className="btn btn-primary px-6">
                  {savingProfile ? "Saving..." : "Next"}
                </button>
              </>
            }
          >
            {errorBox}
            <label className="label">Username (optional)</label>
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder={user?.email}
              maxLength={50}
              className="input"
              autoFocus
            />
            <p className="mt-1 text-xs text-faint">You can change it any time in Settings.</p>
          </Screen>
        )}

        {step === "car" && (
          <Screen
            step={step}
            title="Which car do you drive?"
            subtitle="You can add more cars later."
            onBack={() => goTo("profile")}
            actions={
              <>
                <button onClick={finishLater} className="btn btn-ghost">
                  Skip setup
                </button>
                <button onClick={onCarNext} className="btn btn-primary px-6">
                  Next
                </button>
              </>
            }
          >
            <div className="flex flex-col gap-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="label">Make</label>
                  <input {...register("make")} placeholder="Volkswagen" className="input" autoFocus />
                  {errors.make && <p className="field-error">{errors.make.message}</p>}
                </div>
                <div>
                  <label className="label">Model</label>
                  <input {...register("model")} placeholder="Golf" className="input" />
                  {errors.model && <p className="field-error">{errors.model.message}</p>}
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="label">Year</label>
                  <input type="number" {...register("year")} placeholder="2018" className="input" />
                  {errors.year && <p className="field-error">{errors.year.message}</p>}
                </div>
                <div>
                  <label className="label">Fuel</label>
                  <select {...register("fuelType")} className="input capitalize">
                    {FUEL_TYPES.map((type) => (
                      <option key={type} value={type}>
                        {type}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </div>
          </Screen>
        )}

        {step === "details" && (
          <Screen
            step={step}
            title="A few more details"
            subtitle="The mileage is what every countdown starts from, so make it as close as you can."
            onBack={() => goTo("car")}
            actions={
              <>
                <button onClick={finishLater} className="btn btn-ghost">
                  Skip setup
                </button>
                <button onClick={handleSubmit(onVehicleSubmit)} disabled={isSubmitting} className="btn btn-primary px-6">
                  {isSubmitting ? "Saving..." : "Next"}
                </button>
              </>
            }
          >
            {errorBox}
            <div className="flex flex-col gap-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="label">License plate</label>
                  <input {...register("licensePlate")} placeholder="ABC-1234" className="input uppercase" autoFocus />
                  {errors.licensePlate && <p className="field-error">{errors.licensePlate.message}</p>}
                </div>
                <div>
                  <label className="label">Mileage today (km)</label>
                  <input type="number" {...register("mileage")} placeholder="85000" className="input" />
                  {errors.mileage && <p className="field-error">{errors.mileage.message}</p>}
                </div>
              </div>
              <div>
                <label className="label">VIN (optional)</label>
                <input {...register("vin")} maxLength={17} placeholder="17 characters, on the registration papers" className="input font-mono uppercase" />
                {errors.vin && <p className="field-error">{errors.vin.message}</p>}
              </div>
              <div>
                <label className="label">Color (optional)</label>
                <input {...register("color")} placeholder="Silver" className="input" />
              </div>
            </div>
          </Screen>
        )}

        {step === "lastService" && vehicle && (
          <Screen
            step={step}
            title="When was its last service?"
            subtitle="Roughly is fine. We count from here to tell you when each job is due."
            onBack={() => goTo("details")}
            actions={
              <>
                <button onClick={onDontRemember} disabled={saving} className="btn btn-ghost">
                  I don't remember
                </button>
                <button onClick={onLastServiceNext} className="btn btn-primary px-6">
                  Next
                </button>
              </>
            }
          >
            {errorBox}
            <div className="flex flex-col gap-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="label">Month</label>
                  <select value={month} onChange={(e) => setMonth(Number(e.target.value))} className="input">
                    {MONTHS.map((name, index) => (
                      <option key={name} value={index}>
                        {name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="label">Year</label>
                  <select value={year} onChange={(e) => setYear(Number(e.target.value))} className="input">
                    {years.map((y) => (
                      <option key={y} value={y}>
                        {y}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div>
                <label className="label">Mileage at that service (km)</label>
                <input
                  type="number"
                  min={0}
                  value={mileage}
                  onChange={(e) => setMileage(e.target.value)}
                  placeholder={`Up to ${vehicle.mileage.toLocaleString()}`}
                  className="input"
                  autoFocus
                />
              </div>
            </div>
          </Screen>
        )}

        {step === "whatDone" && vehicle && (
          <Screen
            step={step}
            title="What was done at that service?"
            subtitle="Only tick what you're sure about. Anything left unticked is marked as unknown."
            onBack={() => goTo("lastService")}
            actions={
              <>
                <button onClick={onWhatDoneNext} disabled={saving} className="btn btn-primary px-6">
                  {saving ? "Saving..." : "Next"}
                </button>
              </>
            }
          >
            {errorBox}
            <div className="space-y-2">
              {rules.map((rule) => {
                const checked = doneRuleIds.includes(rule.id);
                return (
                  <label
                    key={rule.id}
                    className={`flex cursor-pointer items-center gap-3 rounded-xl px-4 py-3 text-sm ring-1 ring-inset transition-colors ${
                      checked ? "bg-brand-500/10 ring-brand-500/30" : "bg-surface-2 ring-transparent hover:bg-surface-3"
                    }`}
                  >
                    <input type="checkbox" checked={checked} onChange={() => toggleRule(rule.id)} className="h-4 w-4 accent-sky-500" />
                    <span className="flex-1 font-medium text-fg">{rule.ruleName}</span>
                    <span className="text-xs text-faint">{formatInterval(rule.intervalKm, rule.intervalMonths)}</span>
                  </label>
                );
              })}
            </div>
          </Screen>
        )}

        {step === "done" && vehicle && (
          <Screen
            step={step}
            title="You're all set"
            subtitle={`Your ${vehicle.make} ${vehicle.model} is ready.`}
            onBack={backFromDone}
            actions={
              <>
                <button onClick={finishLater} className="btn btn-ghost">
                  Go to dashboard
                </button>
                <button onClick={() => navigate(`/vehicles/${vehicle.id}`, { replace: true })} className="btn btn-primary px-6">
                  Open my car
                </button>
              </>
            }
          >
            {unknownRules.length > 0 ? (
              <div className="rounded-2xl bg-amber-500/10 p-4 ring-1 ring-inset ring-amber-500/25">
                <p className="flex items-center gap-2 font-medium text-amber-300">
                  <AlertTriangle size={16} /> We don't know when these were last done
                </p>
                <ul className="mt-2 list-inside list-disc text-sm text-fg-soft">
                  {unknownRules.map((rule) => (
                    <li key={rule.id}>{rule.ruleName}</li>
                  ))}
                </ul>
                <p className="mt-3 text-sm text-fg-soft">
                  Check them as soon as you can, in the service book or at a garage, and log them in Service history. Until
                  then we can't tell you when they're due, so they'll stay in "Needs attention" on your dashboard.
                </p>
              </div>
            ) : (
              <div className="flex items-center gap-3 rounded-2xl bg-emerald-500/10 p-4 ring-1 ring-inset ring-emerald-500/25">
                <CheckCircle2 size={20} className="shrink-0 text-emerald-400" />
                <p className="text-sm text-fg-soft">We know when every job was last done, so the countdowns are already running.</p>
              </div>
            )}
          </Screen>
        )}

        {step !== "welcome" && step !== "done" && (
          <p className="mt-6 flex items-center justify-center gap-1.5 text-xs text-faint">
            <Car size={12} /> You can change any of this later.
          </p>
        )}
      </div>
    </div>
  );
};

export default WelcomePage;
