import type { FieldErrors, UseFormRegister } from "react-hook-form";
import { FUEL_TYPES, type CreateVehicleFields } from "@/schemas/vehicle";

type Props = {
  register: UseFormRegister<CreateVehicleFields>;
  errors: FieldErrors<CreateVehicleFields>;
};

const VehicleFormFields = ({ register, errors }: Props) => (
  <>
    <div className="grid grid-cols-2 gap-4">
      <div>
        <label className="label">Make</label>
        <input {...register("make")} placeholder="Volkswagen" className="input" />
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
        <label className="label">Fuel type</label>
        <select {...register("fuelType")} className="input capitalize">
          {FUEL_TYPES.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
      </div>
    </div>

    <div className="grid grid-cols-2 gap-4">
      <div>
        <label className="label">License plate</label>
        <input {...register("licensePlate")} placeholder="ABC-1234" className="input uppercase" />
        {errors.licensePlate && <p className="field-error">{errors.licensePlate.message}</p>}
      </div>
      <div>
        <label className="label">Mileage (km)</label>
        <input type="number" {...register("mileage")} placeholder="85000" className="input" />
        {errors.mileage && <p className="field-error">{errors.mileage.message}</p>}
      </div>
    </div>

    <div>
      <label className="label">VIN (optional)</label>
      <input {...register("vin")} maxLength={17} placeholder="17 characters, on the registration papers" className="input uppercase font-mono" />
      {errors.vin && <p className="field-error">{errors.vin.message}</p>}
    </div>

    <div>
      <label className="label">Color (optional)</label>
      <input {...register("color")} placeholder="Silver" className="input" />
      {errors.color && <p className="field-error">{errors.color.message}</p>}
    </div>
  </>
);

export default VehicleFormFields;
