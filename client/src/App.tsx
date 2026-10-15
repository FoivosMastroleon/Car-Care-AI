import { lazy } from "react";
import { Routes, Route } from "react-router-dom";
import Layout from "@/components/Layout";
import ProtectedRoute from "@/components/ProtectedRoute";
// The first screens people see stay in the main bundle so they appear without an extra download.
import HomePage from "@/pages/HomePage";
import LoginPage from "@/pages/LoginPage";
import RegisterPage from "@/pages/RegisterPage";

// Every other page is downloaded the first time someone opens it. The admin pages never reach
// owners' browsers, and the chat page (with react-markdown) loads only when the chat is opened.
const VehiclesPage = lazy(() => import("@/pages/vehicles/VehiclesPage"));
const VehicleDetailPage = lazy(() => import("@/pages/vehicles/VehicleDetailPage"));
const AssistantPage = lazy(() => import("@/pages/AssistantPage"));
const SettingsPage = lazy(() => import("@/pages/SettingsPage"));
const WelcomePage = lazy(() => import("@/pages/WelcomePage"));
const AdminOverviewPage = lazy(() => import("@/pages/admin/AdminOverviewPage"));
const AdminUsersPage = lazy(() => import("@/pages/admin/AdminUsersPage"));
const AdminRulesPage = lazy(() => import("@/pages/admin/AdminRulesPage"));
const AdminVehiclesPage = lazy(() => import("@/pages/admin/AdminVehiclesPage"));

function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route element={<ProtectedRoute />}>
          <Route path="/" element={<HomePage />} />
          <Route path="/vehicles" element={<VehiclesPage />} />
          <Route path="/vehicles/:id" element={<VehicleDetailPage />} />
          <Route path="/assistant" element={<AssistantPage />} />
          <Route path="/assistant/:conversationId" element={<AssistantPage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Route>

        <Route element={<ProtectedRoute allowedRoles={["admin"]} />}>
          <Route path="/admin" element={<AdminOverviewPage />} />
          <Route path="/admin/users" element={<AdminUsersPage />} />
          <Route path="/admin/rules" element={<AdminRulesPage />} />
          <Route path="/admin/vehicles" element={<AdminVehiclesPage />} />
        </Route>
      </Route>

      {/* Full-screen pages, never with the sidebar: signing in and the setup guide (like a phone or
          Google account setup). Login and register must stay here: if signing in switched them to the
          sidebar layout, React would rebuild the page mid-submit and lose where it meant to go next. */}
      <Route element={<Layout bare />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route element={<ProtectedRoute />}>
          <Route path="/welcome" element={<WelcomePage />} />
        </Route>
      </Route>
    </Routes>
  );
}

export default App;
