import { useRef, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { registerSchema, type RegisterFields } from "@/schemas/auth";
import { useAuth } from "@/context/AuthProvider";
import AuthCard from "@/components/AuthCard";

const RegisterPage = () => {
  const { registerUser, isAuthenticated } = useAuth();
  const submitted = useRef(false);
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFields>({
    resolver: zodResolver(registerSchema),
  });

  const onSubmit = async (data: RegisterFields) => {
    submitted.current = true;
    setError(null);
    try {
      await registerUser(data);
      // New accounts go through the setup guide; it can be skipped at every step.
      navigate("/welcome", { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    }
  };

  // Someone already signed in has nothing to do here, so send them into the app. Not after submitting
  // this form, though: then the page itself decides where to go next.
  if (isAuthenticated && !submitted.current) return <Navigate to="/" replace />;

  return (
    <AuthCard
      title="Create your account"
      subtitle="Maintenance, expenses and an AI mechanic in one place."
      footer={
        <>
          Already have an account?{" "}
          <Link to="/login" className="link font-medium">
            Sign in
          </Link>
        </>
      }
    >
      {error && <p className="alert-error mb-4">{error}</p>}

      <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
        <div>
          <label className="label">Username</label>
          <input {...register("username")} placeholder="johndoe" className="input" />
          {errors.username && <p className="field-error">{errors.username.message}</p>}
        </div>

        <div>
          <label className="label">Email</label>
          <input {...register("email")} type="email" placeholder="you@example.com" className="input" />
          {errors.email && <p className="field-error">{errors.email.message}</p>}
        </div>

        <div>
          <label className="label">Password</label>
          <input {...register("password")} type="password" placeholder="At least 6 characters" className="input" />
          {errors.password && <p className="field-error">{errors.password.message}</p>}
        </div>

        <button type="submit" disabled={isSubmitting} className="btn btn-primary mt-2 w-full py-2.5">
          {isSubmitting ? "Creating account..." : "Create account"}
        </button>
      </form>
    </AuthCard>
  );
};

export default RegisterPage;
