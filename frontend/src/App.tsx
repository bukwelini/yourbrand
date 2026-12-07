import { BrowserRouter, Link, Route, Routes } from "react-router-dom";

import ProtectedRoute from "./components/ProtectedRoute";
import SiteLayout from "./components/layout/SiteLayout";
import { AuthProvider } from "./context/AuthContext";
import AdminDashboardPage from "./pages/AdminDashboardPage";
import AuthPage from "./pages/AuthPage";
import BusinessProfilePage from "./pages/BusinessProfilePage";
import HomePage from "./pages/HomePage";
import OwnerDashboardPage from "./pages/OwnerDashboardPage";
import ProductsPage from "./pages/ProductsPage";
import SearchPage from "./pages/SearchPage";

function NotFoundPage() {
  return (
    <main className="page-shell empty-state">
      <h1>Page not found</h1>
      <p>The page you’re looking for is not here.</p>
      <Link className="button button-primary" to="/">Back home</Link>
    </main>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<SiteLayout />}>
            <Route index element={<HomePage />} />
            <Route path="search" element={<SearchPage />} />
            <Route path="products" element={<ProductsPage />} />
            <Route path="businesses/:businessId" element={<BusinessProfilePage />} />
            <Route path="login" element={<AuthPage mode="login" />} />
            <Route path="register" element={<AuthPage mode="register" />} />
            <Route element={<ProtectedRoute roles={["business_owner", "admin"]} />}>
              <Route path="dashboard" element={<OwnerDashboardPage />} />
            </Route>
            <Route element={<ProtectedRoute roles={["admin"]} />}>
              <Route path="admin" element={<AdminDashboardPage />} />
            </Route>
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
