import { useEffect, useRef, useState } from "react";
import { getMaintenanceStatus } from "@/api/maintenanceStatus";
import { uploadVehiclePhoto, deleteVehiclePhoto } from "@/api/vehicles";
import type { MaintenanceStatus, Vehicle } from "@/types";
import Card from "@/components/Card";
import StatusBadge from "@/components/StatusBadge";

type Props = {
  vehicle: Vehicle;
  onVehicleChange: (vehicle: Vehicle) => void;
};

const OverviewTab = ({ vehicle, onVehicleChange }: Props) => {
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
      <Card>
        <div className="flex items-start gap-6">
          <div className="flex flex-col items-center gap-1 shrink-0">
            <div className="relative w-32 h-32 group">
              {vehicle.photo ? (
                <img src={vehicle.photo} alt="" className="w-32 h-32 object-cover rounded-xl" />
              ) : (
                <div className="w-32 h-32 bg-slate-100 rounded-xl flex items-center justify-center text-4xl">
                  🚗
                </div>
              )}
              <button
                onClick={() => fileInputRef.current?.click()}
                disabled={uploading}
                className="absolute inset-0 flex items-center justify-center rounded-xl bg-slate-900/0 group-hover:bg-slate-900/50 text-transparent group-hover:text-white text-xs font-medium transition-colors"
              >
                {uploading ? "Uploading..." : "Change photo"}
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
              <button onClick={handleRemovePhoto} className="text-xs text-red-600 hover:underline">
                Remove photo
              </button>
            )}
            {photoError && <p className="text-xs text-red-600 max-w-32 text-center">{photoError}</p>}
          </div>
          <div className="grid grid-cols-2 gap-x-8 gap-y-2 text-sm">
            <div>
              <span className="text-slate-400">Make/Model</span>
              <p className="font-medium text-slate-900">
                {vehicle.make} {vehicle.model}
              </p>
            </div>
            <div>
              <span className="text-slate-400">Year</span>
              <p className="font-medium text-slate-900">{vehicle.year}</p>
            </div>
            <div>
              <span className="text-slate-400">License plate</span>
              <p className="font-medium text-slate-900">{vehicle.licensePlate}</p>
            </div>
            <div>
              <span className="text-slate-400">Mileage</span>
              <p className="font-medium text-slate-900">{vehicle.mileage.toLocaleString()} km</p>
            </div>
            <div>
              <span className="text-slate-400">Fuel type</span>
              <p className="font-medium text-slate-900 capitalize">{vehicle.fuelType}</p>
            </div>
            {vehicle.color && (
              <div>
                <span className="text-slate-400">Color</span>
                <p className="font-medium text-slate-900">{vehicle.color}</p>
              </div>
            )}
          </div>
        </div>
      </Card>

      <div>
        <h2 className="text-lg font-semibold text-slate-900 mb-3">Maintenance status</h2>
        {loading ? (
          <p className="text-slate-500 text-sm">Loading...</p>
        ) : statuses.length === 0 ? (
          <Card>
            <p className="text-slate-500 text-sm">No maintenance rules set up yet.</p>
          </Card>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {statuses.map((status) => (
              <Card key={status.ruleId}>
                <div className="flex items-center justify-between mb-2">
                  <h3 className="font-medium text-slate-900">{status.ruleName}</h3>
                  <StatusBadge status={status.status} />
                </div>
                <div className="text-sm text-slate-500 space-y-0.5">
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
                  {!status.lastServiceDate && <p>No history logged yet</p>}
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default OverviewTab;
