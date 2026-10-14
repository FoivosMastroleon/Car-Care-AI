import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Car, Search } from "lucide-react";
import { getAllUsers, getAllVehicles } from "@/api/admin";
import type { User, Vehicle } from "@/types";
import EmptyState from "@/components/EmptyState";
import Spinner from "@/components/Spinner";

const AdminVehiclesPage = () => {
  const navigate = useNavigate();
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([getAllVehicles(), getAllUsers()])
      .then(([vehicleData, userData]) => {
        setVehicles(vehicleData);
        setUsers(userData);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load vehicles"))
      .finally(() => setLoading(false));
  }, []);

  const ownerName = (ownerId: string) => users.find((u) => u.id === ownerId)?.username ?? "Unknown";

  const query = search.trim().toLowerCase();
  const visible = vehicles.filter((v) =>
    !query
      ? true
      : [v.make, v.model, v.licensePlate, v.vin, ownerName(v.ownerId)].some((field) =>
          field.toLowerCase().includes(query)
        )
  );

  return (
    <div>
      <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="page-title">All vehicles</h1>
          <p className="page-subtitle">{vehicles.length} vehicles across all users. Click one to open it.</p>
        </div>
        <div className="relative w-full sm:w-72">
          <Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-faint" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Make, plate, VIN or owner"
            className="input pl-9"
          />
        </div>
      </div>

      {error && <p className="alert-error mb-4">{error}</p>}

      {loading ? (
        <Spinner />
      ) : visible.length === 0 ? (
        <EmptyState icon={Car} title="No vehicles found" text={query ? "Try a different search." : undefined} />
      ) : (
        <div className="card overflow-x-auto p-0">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-line text-left text-xs uppercase tracking-wide text-muted">
                <th className="px-5 py-3 font-medium">Vehicle</th>
                <th className="px-5 py-3 font-medium">Plate</th>
                <th className="px-5 py-3 font-medium">Owner</th>
                <th className="px-5 py-3 font-medium">Fuel</th>
                <th className="px-5 py-3 text-right font-medium">Mileage</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {visible.map((vehicle) => (
                <tr
                  key={vehicle.id}
                  onClick={() => navigate(`/vehicles/${vehicle.id}`)}
                  className="cursor-pointer transition-colors hover:bg-surface-2"
                >
                  <td className="px-5 py-3">
                    <div className="flex items-center gap-3">
                      {vehicle.photo ? (
                        <img src={vehicle.photo} alt="" className="h-9 w-12 rounded-lg object-cover" />
                      ) : (
                        <span className="flex h-9 w-12 items-center justify-center rounded-lg bg-surface-3 text-faint">
                          <Car size={16} />
                        </span>
                      )}
                      <div>
                        <p className="font-medium text-fg">
                          {vehicle.make} {vehicle.model}
                        </p>
                        <p className="text-xs text-muted">{vehicle.year}</p>
                      </div>
                    </div>
                  </td>
                  <td className="whitespace-nowrap px-5 py-3 font-mono text-fg-soft">{vehicle.licensePlate}</td>
                  <td className="px-5 py-3 text-fg-soft">{ownerName(vehicle.ownerId)}</td>
                  <td className="px-5 py-3 capitalize text-muted">{vehicle.fuelType}</td>
                  <td className="whitespace-nowrap px-5 py-3 text-right text-fg-soft">
                    {vehicle.mileage.toLocaleString()} km
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

export default AdminVehiclesPage;
