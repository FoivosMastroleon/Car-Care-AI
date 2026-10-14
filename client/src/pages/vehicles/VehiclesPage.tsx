import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Car, Fuel, Gauge, Plus } from "lucide-react";
import { getMyVehicles, createVehicle } from "@/api/vehicles";
import { createVehicleSchema, type CreateVehicleFields } from "@/schemas/vehicle";
import type { Vehicle } from "@/types";
import Modal from "@/components/Modal";
import EmptyState from "@/components/EmptyState";
import Spinner from "@/components/Spinner";
import VehicleFormFields from "@/components/VehicleFormFields";

const VehiclesPage = () => {
  const navigate = useNavigate();
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [loading, setLoading] = useState(true);
  const [showAddModal, setShowAddModal] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<CreateVehicleFields>({
    resolver: zodResolver(createVehicleSchema),
  });

  const loadVehicles = async () => {
    setLoading(true);
    try {
      setVehicles(await getMyVehicles());
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadVehicles();
  }, []);

  const openAddModal = () => {
    setError(null);
    reset({ fuelType: "petrol" });
    setShowAddModal(true);
  };

  const onSubmit = async (data: CreateVehicleFields) => {
    setError(null);
    try {
      await createVehicle(data);
      setShowAddModal(false);
      await loadVehicles();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add vehicle");
    }
  };

  return (
    <div>
      <div className="mb-6 flex items-end justify-between gap-4">
        <div>
          <h1 className="page-title">Vehicles</h1>
          <p className="page-subtitle">Everything you drive, in one place.</p>
        </div>
        <button onClick={openAddModal} className="btn btn-primary">
          <Plus size={16} /> Add vehicle
        </button>
      </div>

      {loading ? (
        <Spinner />
      ) : vehicles.length === 0 ? (
        <EmptyState
          icon={Car}
          title="No vehicles yet"
          text="Add your first vehicle to start tracking its maintenance, expenses and reminders."
          action={
            <button onClick={openAddModal} className="btn btn-primary">
              <Plus size={16} /> Add vehicle
            </button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {vehicles.map((vehicle) => (
            <div
              key={vehicle.id}
              onClick={() => navigate(`/vehicles/${vehicle.id}`)}
              className="card card-interactive group overflow-hidden p-0"
            >
              <div className="relative h-40 overflow-hidden bg-surface-2">
                {vehicle.photo ? (
                  <img
                    src={vehicle.photo}
                    alt={`${vehicle.make} ${vehicle.model}`}
                    className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-105"
                  />
                ) : (
                  <div className="flex h-full items-center justify-center bg-linear-to-br from-surface-3 to-surface-2 text-faint">
                    <Car size={48} strokeWidth={1.25} />
                  </div>
                )}
                <div className="absolute inset-x-0 bottom-0 h-16 bg-linear-to-t from-surface to-transparent" />
                <span className="chip absolute left-3 top-3 bg-black/50 font-mono text-fg ring-1 ring-inset ring-white/10 backdrop-blur">
                  {vehicle.licensePlate}
                </span>
              </div>
              <div className="p-5 pt-3">
                <h3 className="font-semibold text-fg">
                  {vehicle.make} {vehicle.model}
                </h3>
                <p className="text-sm text-muted">{vehicle.year}</p>
                <div className="mt-4 flex items-center justify-between text-sm">
                  <span className="flex items-center gap-1.5 text-fg-soft">
                    <Gauge size={15} className="text-brand-400" />
                    {vehicle.mileage.toLocaleString()} km
                  </span>
                  <span className="chip bg-brand-500/10 capitalize text-brand-300 ring-1 ring-inset ring-brand-500/20">
                    <Fuel size={12} />
                    {vehicle.fuelType}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {showAddModal && (
        <Modal title="Add vehicle" onClose={() => setShowAddModal(false)}>
          {error && <p className="alert-error mb-4">{error}</p>}
          <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
            <VehicleFormFields register={register} errors={errors} />
            <button type="submit" disabled={isSubmitting} className="btn btn-primary mt-2 w-full py-2.5">
              {isSubmitting ? "Adding..." : "Add vehicle"}
            </button>
          </form>
        </Modal>
      )}
    </div>
  );
};

export default VehiclesPage;
