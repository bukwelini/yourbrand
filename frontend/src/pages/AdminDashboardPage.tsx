import { useEffect, useState, type FormEvent } from "react";

import { useAuth } from "../context/AuthContext";
import {
  createCategory,
  deleteCategory,
  getAdminCategories,
  getAdminBusinesses,
  getAdminUsers,
  updateCategory,
  updateBusinessVerification,
  updateUserStatus,
} from "../services/businesses";
import type { Business, Category, User } from "../types/business";
import { formatBusinessLocation } from "../utils/location";

export default function AdminDashboardPage() {
  const { accessToken, user } = useAuth();
  const [businesses, setBusinesses] = useState<Business[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyKey, setBusyKey] = useState("");
  const [error, setError] = useState("");

  async function reload() {
    if (!accessToken) return;
    setError("");
    try {
      const [allBusinesses, allUsers] = await Promise.all([
        getAdminBusinesses(accessToken),
        getAdminUsers(accessToken),
      ]);
      setBusinesses(allBusinesses);
      setUsers(allUsers);
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not load admin data.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void reload();
  }, [accessToken]);

  async function changeVerification(
    businessId: number,
    status: Business["verification_status"],
  ) {
    if (!accessToken) return;
    setBusyKey(`business-${businessId}`);
    setError("");
    try {
      const updated = await updateBusinessVerification(
        businessId,
        status,
        accessToken,
      );
      setBusinesses((current) =>
        current.map((business) => business.id === businessId ? updated : business),
      );
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not update verification.");
    } finally {
      setBusyKey("");
    }
  }

  async function changeUserStatus(target: User) {
    if (!accessToken) return;
    setBusyKey(`user-${target.id}`);
    setError("");
    try {
      const updated = await updateUserStatus(
        target.id,
        !target.is_active,
        accessToken,
      );
      setUsers((current) =>
        current.map((item) => item.id === target.id ? updated : item),
      );
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not update user.");
    } finally {
      setBusyKey("");
    }
  }

  if (loading) {
    return <main className="page-shell"><p className="status-message">Loading admin dashboard…</p></main>;
  }

  return (
    <main className="page-shell dashboard-page">
      <div className="dashboard-heading">
        <div>
          <p className="eyebrow">ADMINISTRATION</p>
          <h1>Admin dashboard</h1>
          <p>Review business profiles and manage account access.</p>
        </div>
        <div className="admin-totals">
          <span>{businesses.length} businesses</span>
          <span>{users.length} users</span>
        </div>
      </div>
      {error && <p className="error-message" role="alert">{error}</p>}

      <section className="panel admin-panel">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">BUSINESS DIRECTORY</p>
            <h2>Business verification</h2>
          </div>
        </div>
        {businesses.length ? (
          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Business</th>
                  <th>Owner</th>
                  <th>Status</th>
                  <th>Change status</th>
                </tr>
              </thead>
              <tbody>
                {businesses.map((business) => (
                  <tr key={business.id}>
                    <td>
                      <strong>{business.name}</strong>
                      <span className="table-subtitle">{formatBusinessLocation(business)}</span>
                    </td>
                    <td>#{business.owner_id}</td>
                    <td>
                      <span className={`status-pill status-${business.verification_status}`}>
                        {business.verification_status}
                      </span>
                    </td>
                    <td>
                      <select
                        aria-label={`Verification status for ${business.name}`}
                        value={business.verification_status}
                        disabled={busyKey === `business-${business.id}`}
                        onChange={(event) => {
                          const status = event.target.value;
                          if (
                            status === "pending" ||
                            status === "approved" ||
                            status === "rejected"
                          ) {
                            void changeVerification(business.id, status);
                          }
                        }}
                      >
                        <option value="pending">Pending</option>
                        <option value="approved">Approved</option>
                        <option value="rejected">Rejected</option>
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <p className="muted-copy">No businesses have been created.</p>}
      </section>

      <section className="panel admin-panel">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">ACCOUNT ACCESS</p>
            <h2>Users</h2>
          </div>
        </div>
        {users.length ? (
          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Role</th>
                  <th>Access</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {users.map((target) => (
                  <tr key={target.id}>
                    <td>{target.full_name}</td>
                    <td>{target.email}</td>
                    <td>{target.role.replace("_", " ")}</td>
                    <td>
                      <span className={`status-pill ${target.is_active ? "status-approved" : "status-rejected"}`}>
                        {target.is_active ? "Active" : "Disabled"}
                      </span>
                    </td>
                    <td className="table-action">
                      {target.id !== user?.id && (
                        <button
                          className={`button small ${target.is_active ? "button-danger" : "button-outline"}`}
                          type="button"
                          disabled={busyKey === `user-${target.id}`}
                          onClick={() => void changeUserStatus(target)}
                        >
                          {target.is_active ? "Disable" : "Enable"}
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <p className="muted-copy">No users found.</p>}
      </section>
      {accessToken && <CategoryManagement accessToken={accessToken} />}
    </main>
  );
}

function CategoryManagement({ accessToken }: { accessToken: string }) {
  const [categories, setCategories] = useState<Category[]>([]);
  const [name, setName] = useState("");
  const [parentId, setParentId] = useState("");
  const [editing, setEditing] = useState<Category | null>(null);
  const [editName, setEditName] = useState("");
  const [editParentId, setEditParentId] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function reload() {
    try {
      setCategories(await getAdminCategories(accessToken));
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not load categories.");
    }
  }

  useEffect(() => {
    void reload();
  }, [accessToken]);

  async function addCategory(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError("");
    try {
      await createCategory(
        { name: name.trim(), parent_id: parentId ? Number(parentId) : null },
        accessToken,
      );
      setName("");
      setParentId("");
      await reload();
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not add category.");
    } finally {
      setSaving(false);
    }
  }

  async function saveCategory(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!editing) return;
    setSaving(true);
    setError("");
    try {
      await updateCategory(
        editing.id,
        { name: editName.trim(), parent_id: editParentId ? Number(editParentId) : null },
        accessToken,
      );
      setEditing(null);
      await reload();
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not update category.");
    } finally {
      setSaving(false);
    }
  }

  async function removeCategory(category: Category) {
    if (!window.confirm(`Delete "${category.name}"? Categories in use cannot be deleted.`)) {
      return;
    }
    setError("");
    try {
      await deleteCategory(category.id, accessToken);
      await reload();
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not delete category.");
    }
  }

  async function changeCategoryStatus(category: Category) {
    setSaving(true);
    setError("");
    try {
      await updateCategory(
        category.id,
        { is_active: !category.is_active },
        accessToken,
      );
      await reload();
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not update category.");
    } finally {
      setSaving(false);
    }
  }

  const allParents = categories.filter((category) => category.parent_id === null);
  const parents = allParents.filter((category) => category.is_active);

  return (
    <section className="panel admin-panel">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">MARKETPLACE TAXONOMY</p>
          <h2>Categories</h2>
        </div>
      </div>
      <form className="inline-form" onSubmit={(event) => void addCategory(event)}>
        <label className="filter-field">
          <span>Category name</span>
          <input required maxLength={120} value={name} onChange={(event) => setName(event.target.value)} />
        </label>
        <label className="filter-field">
          <span>Parent category</span>
          <select value={parentId} onChange={(event) => setParentId(event.target.value)}>
            <option value="">Top-level category</option>
            {parents.map((parent) => (
              <option key={parent.id} value={parent.id}>{parent.name}</option>
            ))}
          </select>
        </label>
        <button className="button button-outline" disabled={saving}>Add category</button>
      </form>
      {error && <p className="error-message" role="alert">{error}</p>}

      {editing && (
        <form className="inline-form" onSubmit={(event) => void saveCategory(event)}>
          <label className="filter-field">
            <span>Edit category</span>
            <input required maxLength={120} value={editName} onChange={(event) => setEditName(event.target.value)} />
          </label>
          <label className="filter-field">
            <span>Parent category</span>
            <select value={editParentId} onChange={(event) => setEditParentId(event.target.value)}>
              <option value="">Top-level category</option>
              {parents.filter((parent) => parent.id !== editing.id).map((parent) => (
                <option key={parent.id} value={parent.id}>{parent.name}</option>
              ))}
            </select>
          </label>
          <button className="button button-primary" disabled={saving}>Save category</button>
          <button className="button button-quiet" type="button" onClick={() => setEditing(null)}>Cancel</button>
        </form>
      )}

      <div className="admin-table-wrap">
        <table className="admin-table">
          <thead>
            <tr><th>Category</th><th>Parent</th><th>Status</th><th>Actions</th></tr>
          </thead>
          <tbody>
            {categories.map((category) => (
              <tr key={category.id}>
                <td>{category.name}</td>
                <td>{allParents.find((parent) => parent.id === category.parent_id)?.name ?? "—"}</td>
                <td>{category.is_active ? "Active" : "Archived"}</td>
                <td className="table-action">
                  <button
                    className="button button-outline small"
                    type="button"
                    onClick={() => {
                      setEditing(category);
                      setEditName(category.name);
                      setEditParentId(category.parent_id?.toString() ?? "");
                    }}
                  >
                    Edit
                  </button>
                  <button
                    className="button button-quiet small"
                    type="button"
                    disabled={saving}
                    onClick={() => void changeCategoryStatus(category)}
                  >
                    {category.is_active ? "Archive" : "Activate"}
                  </button>
                  <button className="button button-quiet small" type="button" onClick={() => void removeCategory(category)}>
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
