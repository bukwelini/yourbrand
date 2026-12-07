import { Navigate, Outlet, useLocation } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import type { User } from "../types/business";

export default function ProtectedRoute({
  roles,
}: {
  roles?: User["role"][];
}) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return <p className="status-message page-shell">Checking your session…</p>;
  }
  if (!user) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }
  if (roles && !roles.includes(user.role)) {
    return <Navigate to="/" replace />;
  }
  return <Outlet />;
}
