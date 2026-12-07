import { Link, NavLink, Outlet } from "react-router-dom";

import { useAuth } from "../../context/AuthContext";

export default function SiteLayout() {
  const { user, signOut } = useAuth();

  return (
    <>
      <header className="site-header">
        <div className="site-header-inner">
          <Link className="brand" to="/" aria-label="YourBrand home">
            <span className="brand-mark">Y</span>
            <span>YourBrand</span>
          </Link>
          <nav className="site-nav" aria-label="Main navigation">
            <NavLink to="/" end>
              Home
            </NavLink>
            <NavLink to="/search">Explore</NavLink>
            <NavLink to="/products">Products</NavLink>
            {user?.role === "business_owner" && (
              <NavLink to="/dashboard">My business</NavLink>
            )}
            {user?.role === "admin" && (
              <NavLink to="/admin">Admin</NavLink>
            )}
          </nav>
          <div className="account-nav">
            {user ? (
              <>
                <span className="account-name">{user.full_name}</span>
                <button className="button button-quiet" onClick={signOut}>
                  Sign out
                </button>
              </>
            ) : (
              <>
                <Link className="button button-quiet" to="/login">
                  Sign in
                </Link>
                <Link className="button button-primary small" to="/register">
                  Create account
                </Link>
              </>
            )}
          </div>
        </div>
      </header>
      <Outlet />
      <footer className="site-footer">
        <span>YourBrand</span>
        <span>Discover and support local.</span>
      </footer>
    </>
  );
}
