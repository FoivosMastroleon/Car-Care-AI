import { useCallback, useEffect, useState } from "react";
import { useParams, Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowLeft, Bell, LayoutGrid, ListChecks, Pencil, Receipt, Sparkles, Trash2, Wrench } from "lucide-react";
import { getVehicleById, updateVehicle, deleteVehicle } from "@/api/vehicles";
import { createVehicleSchema, type CreateVehicleFields } from "@/schemas/vehicle";
import type { Vehicle } from "@/types";
import Modal from "@/components/Modal";
import Spinner from "@/components/Spinner";
import VehicleFormFields from "@/components/VehicleFormFields";
import OverviewTab from "@/pages/vehicles/tabs/OverviewTab";
import RulesTab from "@/pages/vehicles/tabs/RulesTab";
import RecordsTab from "@/pages/vehicles/tabs/RecordsTab";
import ExpensesTab from "@/pages/vehicles/tabs/ExpensesTab";
import RemindersTab from "@/pages/vehicles/tabs/RemindersTab";

const TABS = [
  { name: "Overview", icon: LayoutGrid },
  { name: "Rules", icon: ListChecks },
  { name: "Records", icon: Wrench },
  { name: "Expenses", icon: Receipt },
  { name: "Reminders", icon: Bell },
] as const;
type Tab = (typeof TABS)[number]["name"];

const VehicleDetailPage = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [vehicle, setVehicle] = useState<Vehicle | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<Tab>("Overview");
  // Set by "Log last service" on the Overview; the Records tab opens its form for this rule.
  const [logRuleId, setLogRuleId] = useState<string | null>(null);

  const logService = (ruleId: string) => {
    setLogRuleId(ruleId);
    setActiveTab("Records");
  };
  const [showEditModal, setShowEditModal] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<CreateVehicleFields>({
    resolver: zodResolver(createVehicleSchema),
  });

  const reloadVehicle = useCallback(() => {
    if (!id) return;
    getVehicleById(id)
      .then(setVehicle)
      .catch((err) => setLoadError(err instanceof Error ? err.message : "Failed to load vehicle"));
  }, [id]);

  useEffect(() => {
    reloadVehicle();
  }, [reloadVehicle]);

  const openEditModal = () => {
    if (!vehicle) return;
    setError(null);
    reset({
      make: vehicle.make,
      model: vehicle.model,
      year: vehicle.year,
      licensePlate: vehicle.licensePlate,
      vin: vehicle.vin ?? "",
      mileage: vehicle.mileage,
      color: vehicle.color ?? undefined,
      fuelType: vehicle.fuelType,
    });
    setShowEditModal(true);
  };

  const onEditSubmit = async (data: CreateVehicleFields) => {
    if (!id) return;
    setError(null);
    try {
      setVehicle(await updateVehicle(id, data));
      setShowEditModal(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update vehicle");
    }
  };

  const handleDelete = async () => {
    if (!id) return;
    if (!window.confirm("Delete this vehicle and all of its data? This cannot be undone.")) return;
    await deleteVehicle(id);
    navigate("/vehicles");
  };

  if (loadError) return <p className="alert-error">{loadError}</p>;
  if (!vehicle || !id) return <Spinner />;

  return (
    <div>
      <Link to="/vehicles" className="inline-flex items-center gap-1.5 text-sm text-muted transition-colors hover:text-fg">
        <ArrowLeft size={16} /> Vehicles
      </Link>

      <div className="mb-6 mt-3 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="page-title">
            {vehicle.make} {vehicle.model}
          </h1>
          <p className="page-subtitle">
            {vehicle.year} · <span className="font-mono">{vehicle.licensePlate}</span>
          </p>
        </div>
        <div className="flex gap-2">
          <Link to={`/assistant?vehicleId=${vehicle.id}`} className="btn btn-primary">
            <Sparkles size={16} /> Ask AI
          </Link>
          <button onClick={openEditModal} className="btn btn-secondary">
            <Pencil size={15} /> Edit
          </button>
          <button onClick={handleDelete} className="btn btn-danger" aria-label="Delete vehicle">
            <Trash2 size={15} />
          </button>
        </div>
      </div>

      <div className="mb-6 flex gap-1 overflow-x-auto rounded-2xl border border-line bg-surface p-1">
        {TABS.map(({ name, icon: Icon }) => (
          <button
            key={name}
            onClick={() => setActiveTab(name)}
            className={`flex items-center gap-2 whitespace-nowrap rounded-xl px-4 py-2 text-sm font-medium transition-colors ${
              activeTab === name
                ? "bg-surface-3 text-fg shadow-sm ring-1 ring-inset ring-line-strong"
                : "text-muted hover:text-fg"
            }`}
          >
            <Icon size={16} className={activeTab === name ? "text-brand-400" : ""} />
            {name}
          </button>
        ))}
      </div>

      {activeTab === "Overview" && <OverviewTab vehicle={vehicle} onVehicleChange={setVehicle} onLogService={logService} />}
      {activeTab === "Rules" && <RulesTab vehicleId={id} />}
      {activeTab === "Records" && (
        <RecordsTab
          vehicleId={id}
          onRecordsChange={reloadVehicle}
          logRuleId={logRuleId}
          onLogRuleHandled={() => setLogRuleId(null)}
        />
      )}
      {activeTab === "Expenses" && <ExpensesTab vehicleId={id} />}
      {activeTab === "Reminders" && <RemindersTab vehicleId={id} />}

      {showEditModal && (
        <Modal title="Edit vehicle" onClose={() => setShowEditModal(false)}>
          {error && <p className="alert-error mb-4">{error}</p>}
          <form onSubmit={handleSubmit(onEditSubmit)} className="flex flex-col gap-4">
            <VehicleFormFields register={register} errors={errors} />
            <button type="submit" disabled={isSubmitting} className="btn btn-primary mt-2 w-full py-2.5">
              {isSubmitting ? "Saving..." : "Save changes"}
            </button>
          </form>
        </Modal>
      )}
    </div>
  );
};

export default VehicleDetailPage;
