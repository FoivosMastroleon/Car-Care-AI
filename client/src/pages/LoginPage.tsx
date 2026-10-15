import { useRef, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Link, Navigate, useNavigate, useLocation } from "react-router-dom";
import { loginSchema, type LoginFields } from "@/schemas/auth";
import { useAuth } from "@/context/AuthProvider";
import AuthCard from "@/components/AuthCard";

const LoginPage = () => {
  const { loginUser, isAuthenticated } = useAuth();
  const submitted = useRef(false);
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: { pathname: string } })?.from?.pathname ?? "/";
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFields>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (data: LoginFields) => {
    submitted.current = true;
    setError(null);
    try {
      await loginUser(data);
      navigate(from, { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed");
    }
  };

  // Someone already signed in has nothing to do here, so send them into the app. Not after submitting
  // this form, though: then the page itself decides where to go next.
  if (isAuthenticated && !submitted.current) return <Navigate to="/" replace />;

  return (
    <AuthCard
      title="Welcome back"
      subtitle="Sign in to keep track of your vehicles."
      footer={
        <>
          No account?{" "}
          <Link to="/register" className="link font-medium">
            Create one
          </Link>
        </>
      }
    >
      {error && <p className="alert-error mb-4">{error}</p>}

      <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
        <div>
          <label className="label">Email</label>
          <input {...register("email")} type="email" placeholder="you@example.com" className="input" />
          {errors.email && <p className="field-error">{errors.email.message}</p>}
        </div>

        <div>
          <label className="label">Password</label>
          <input {...register("password")} type="password" placeholder="••••••••" className="input" />
          {errors.password && <p className="field-error">{errors.password.message}</p>}
        </div>

        <button type="submit" disabled={isSubmitting} className="btn btn-primary mt-2 w-full py-2.5">
          {isSubmitting ? "Signing in..." : "Sign in"}
        </button>
      </form>
    </AuthCard>
  );
};

export default LoginPage;
