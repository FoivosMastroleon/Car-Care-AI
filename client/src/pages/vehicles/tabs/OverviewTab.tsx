import { useEffect, useRef, useState } from "react";
import { Calendar, Camera, Car, Fuel, Gauge, Hash, Palette, Plus, Trash2, Wrench } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { getMaintenanceStatus } from "@/api/maintenanceStatus";
import { uploadVehiclePhoto, deleteVehiclePhoto } from "@/api/vehicles";
import type { MaintenanceDueStatus, MaintenanceStatus, Vehicle } from "@/types";
import Card from "@/components/Card";
import EmptyState from "@/components/EmptyState";
import Spinner from "@/components/Spinner";
import RuleKindChip from "@/components/RuleKindChip";
import StatusBadge from "@/components/StatusBadge";
import { formatInterval, ruleKind } from "@/lib/rules";

type Props = {
  vehicle: Vehicle;
  onVehicleChange: (vehicle: Vehicle) => void;
  // Opens the Service history tab with a new record for this rule.
  onLogService: (ruleId: string) => void;
};

const BAR_COLORS: Record<MaintenanceDueStatus, string> = {
  ok: "bg-emerald-400",
  due_soon: "bg-amber-400",
  overdue: "bg-rose-400",
  no_history: "bg-slate-500",
};

// How much of the interval is used up, 0..1, taking the worse of km and time.
const usedFraction = (status: MaintenanceStatus) => {
  const fractions: number[] = [];
  if (status.intervalKm && status.remainingKm != null) {
    fractions.push(1 - status.remainingKm / status.intervalKm);
  }
  if (status.intervalMonths && status.remainingDays != null) {
    fractions.push(1 - status.remainingDays / (status.intervalMonths * 30.4));
  }
  if (fractions.length === 0) return null;
  return Math.min(1, Math.max(0, Math.max(...fractions)));
};

const Spec = ({ icon: Icon, label, value }: { icon: LucideIcon; label: string; value: string }) => (
  <div className="flex items-center gap-3 rounded-xl bg-surface-2 px-3 py-2.5">
    <Icon size={16} className="shrink-0 text-brand-400" />
    <div className="min-w-0">
      <p className="text-[11px] uppercase tracking-wide text-muted">{label}</p>
      <p className="truncate text-sm font-medium capitalize text-fg">{value}</p>
    </div>
  </div>
);

const OverviewTab = ({ vehicle, onVehicleChange, onLogService }: Props) => {
  const [statuses, setStatuses] = useState<MaintenanceStatus[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [photoError, setPhotoError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    getMaintenanceStatus(vehicle.id)
      .then(setStatuses)
      .finally(() => setLoading(false));
  }, [vehicle.id]);

  const handlePhotoSelected = async (file: File) => {
    setUploading(true);
    setPhotoError(null);
    try {
      onVehicleChange(await uploadVehiclePhoto(vehicle.id, file));
    } catch (err) {
      setPhotoError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  const handleRemovePhoto = async () => {
    setPhotoError(null);
    try {
      onVehicleChange(await deleteVehiclePhoto(vehicle.id));
    } catch (err) {
      setPhotoError(err instanceof Error ? err.message : "Failed to remove photo");
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <Card className="grid grid-cols-1 gap-6 md:grid-cols-[18rem_1fr]">
        <div>
          <div className="group relative aspect-[4/3] overflow-hidden rounded-xl bg-surface-2">
            {vehicle.photo ? (
              <img src={vehicle.photo} alt="" className="h-full w-full object-cover" />
            ) : (
              <div className="flex h-full items-center justify-center bg-linear-to-br from-surface-3 to-surface-2 text-faint">
                <Car size={56} strokeWidth={1.25} />
              </div>
            )}
            <button
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
              className="absolute inset-0 flex items-center justify-center gap-2 bg-black/0 text-sm font-medium text-transparent transition-colors group-hover:bg-black/55 group-hover:text-white"
            >
              <Camera size={18} />
              {uploading ? "Uploading..." : vehicle.photo ? "Change photo" : "Add photo"}
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              className="hidden"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) handlePhotoSelected(file);
                e.target.value = "";
              }}
            />
          </div>
          {vehicle.photo && (
            <button onClick={handleRemovePhoto} className="btn btn-ghost btn-sm mt-2 w-full">
              <Trash2 size={14} /> Remove photo
            </button>
          )}
          {photoError && <p className="field-error text-center">{photoError}</p>}
        </div>

        <div className="grid content-start grid-cols-1 gap-3 sm:grid-cols-2">
          <Spec icon={Car} label="Make / model" value={`${vehicle.make} ${vehicle.model}`} />
          <Spec icon={Calendar} label="Year" value={String(vehicle.year)} />
          <Spec icon={Gauge} label="Mileage" value={`${vehicle.mileage.toLocaleString()} km`} />
          <Spec icon={Fuel} label="Fuel" value={vehicle.fuelType} />
          <Spec icon={Hash} label="VIN" value={vehicle.vin ?? "Not added"} />
          {vehicle.color && <Spec icon={Palette} label="Color" value={vehicle.color} />}
        </div>
      </Card>

      <div>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted">Maintenance status</h2>
        {loading ? (
          <Spinner />
        ) : statuses.length === 0 ? (
          <EmptyState icon={Wrench} title="No maintenance rules" text="Add a rule in the Rules tab to start tracking." />
        ) : (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {statuses.map((status) => {
              const used = usedFraction(status);
              return (
                <Card key={status.ruleId} className="flex flex-col gap-3">
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <h3 className="font-medium text-fg">{status.ruleName}</h3>
                      <div className="mt-1 flex flex-wrap items-center gap-1.5">
                        <RuleKindChip kind={ruleKind(status)} />
                        <span className="text-xs text-faint">{formatInterval(status.intervalKm, status.intervalMonths)}</span>
                      </div>
                    </div>
                    <StatusBadge status={status.status} />
                  </div>
                  {used != null && (
                    <div className="h-1.5 overflow-hidden rounded-full bg-surface-3">
                      <div
                        className={`h-full rounded-full ${BAR_COLORS[status.status]}`}
                        style={{ width: `${Math.round(used * 100)}%` }}
                      />
                    </div>
                  )}
                  <div className="space-y-0.5 text-sm text-muted">
                    {status.remainingKm != null && (
                      <p>
                        {status.remainingKm >= 0
                          ? `${status.remainingKm.toLocaleString()} km left`
                          : `${Math.abs(status.remainingKm).toLocaleString()} km overdue`}
                      </p>
                    )}
                    {status.remainingDays != null && (
                      <p>
                        {status.remainingDays >= 0
                          ? `${status.remainingDays} days left`
                          : `${Math.abs(status.remainingDays)} days overdue`}
                      </p>
                    )}
                    {status.lastServiceDate ? (
                      <p className="text-xs text-faint">
                        Last done {new Date(status.lastServiceDate).toLocaleDateString()}
                      </p>
                    ) : (
                      <>
                        <p>We don't know when this was last done.</p>
                        <button onClick={() => onLogService(status.ruleId)} className="btn btn-secondary btn-sm mt-2">
                          <Plus size={14} /> Log last service
                        </button>
                      </>
                    )}
                  </div>
                </Card>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};

export default OverviewTab;
