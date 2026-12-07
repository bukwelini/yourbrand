import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import { getMediaUrl } from "../services/api";
import CategoryOptions from "../components/common/CategoryOptions";
import NigeriaLocationFields from "../components/business/NigeriaLocationFields";
import {
  createBusinessProduct,
  createBusiness,
  createService,
  deleteBusiness,
  deleteBusinessImage,
  deleteBusinessProduct,
  deleteContact,
  deleteService,
  getCategories,
  getBusinessProducts,
  getMyBusinesses,
  getMyBusinessAnalytics,
  saveContact,
  updateBusiness,
  updateService,
  uploadBusinessImage,
  type BusinessPayload,
  type ProductPayload,
} from "../services/businesses";
import type {
  Business,
  BusinessAnalytics,
  Category,
  Product,
} from "../types/business";

const EMPTY_BUSINESS: BusinessPayload = {
  category_id: 0,
  category_ids: [],
  name: "",
  description: null,
  state: null,
  city: null,
  location: null,
  address: null,
  website_url: null,
};

function nullable(value: string): string | null {
  const trimmed = value.trim();
  return trimmed ? trimmed : null;
}

export default function OwnerDashboardPage() {
  const { accessToken } = useAuth();
  const [businesses, setBusinesses] = useState<Business[]>([]);
  const [analytics, setAnalytics] = useState<BusinessAnalytics[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function reload() {
    if (!accessToken) return;
    setError("");
    try {
      const [ownedBusinesses, ownerAnalytics, availableCategories] =
        await Promise.all([
          getMyBusinesses(accessToken),
          getMyBusinessAnalytics(accessToken),
          getCategories(),
        ]);
      setBusinesses(ownedBusinesses);
      setAnalytics(ownerAnalytics);
      setCategories(availableCategories);
      setSelectedId((current) =>
        current && ownedBusinesses.some((item) => item.id === current)
          ? current
          : ownedBusinesses[0]?.id ?? null,
      );
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not load dashboard.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void reload();
  }, [accessToken]);

  const selectedBusiness =
    businesses.find((business) => business.id === selectedId) ?? null;

  useEffect(() => {
    if (!accessToken || selectedId === null) {
      setProducts([]);
      return;
    }
    let active = true;
    getBusinessProducts(selectedId, accessToken)
      .then((items) => {
        if (active) setProducts(items);
      })
      .catch((reason: unknown) => {
        if (active) {
          setError(reason instanceof Error ? reason.message : "Could not load products.");
        }
      });
    return () => {
      active = false;
    };
  }, [accessToken, selectedId]);

  async function reloadProducts(businessId: number) {
    if (!accessToken) return;
    setProducts(await getBusinessProducts(businessId, accessToken));
  }
  const totals = analytics.reduce(
    (result, item) => ({
      views: result.views + item.profile_views,
      clicks: result.clicks + item.contact_clicks,
    }),
    { views: 0, clicks: 0 },
  );

  async function saveProfile(
    payload: BusinessPayload,
    businessId: number | null,
  ) {
    if (!accessToken) return;
    const savedBusiness = businessId
      ? await updateBusiness(businessId, payload, accessToken)
      : await createBusiness(payload, accessToken);
    await reload();
    setSelectedId(savedBusiness.id);
  }

  async function removeBusiness(businessId: number) {
    if (!accessToken) return;
    if (!window.confirm("Delete this business profile and its content?")) return;
    try {
      await deleteBusiness(businessId, accessToken);
      await reload();
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not delete business.");
    }
  }

  if (loading) {
    return <main className="page-shell"><p className="status-message">Loading your dashboard…</p></main>;
  }

  return (
    <main className="page-shell dashboard-page">
      <div className="dashboard-heading">
        <div>
          <p className="eyebrow">BUSINESS OWNER</p>
          <h1>Your dashboard</h1>
          <p>Manage your profile and see how customers find you.</p>
        </div>
        <button className="button button-primary" onClick={() => setSelectedId(null)}>
          Add business
        </button>
      </div>
      {error && <p className="error-message" role="alert">{error}</p>}

      <div className="analytics-summary">
        <article className="analytics-card">
          <span>Total profile views</span>
          <strong>{totals.views}</strong>
        </article>
        <article className="analytics-card">
          <span>Total contact clicks</span>
          <strong>{totals.clicks}</strong>
        </article>
      </div>

      <div className="dashboard-layout">
        <aside className="dashboard-sidebar">
          <h2>Your businesses</h2>
          {businesses.length ? (
            <div className="business-selector">
              {businesses.map((business) => (
                <button
                  className={`business-select ${business.id === selectedId ? "selected" : ""}`}
                  key={business.id}
                  type="button"
                  onClick={() => setSelectedId(business.id)}
                >
                  <span>{business.name}</span>
                  <span className={`status-pill status-${business.verification_status}`}>
                    {business.verification_status}
                  </span>
                </button>
              ))}
            </div>
          ) : (
            <p className="muted-copy">Create your first business profile.</p>
          )}
        </aside>
        <div className="dashboard-content">
          <BusinessEditor
            key={selectedBusiness?.id ?? "new"}
            business={selectedBusiness}
            categories={categories}
            products={products}
            onSave={saveProfile}
            onDelete={selectedBusiness ? () => removeBusiness(selectedBusiness.id) : undefined}
            accessToken={accessToken ?? ""}
            onRefresh={reload}
            onRefreshProducts={reloadProducts}
          />
        </div>
      </div>
    </main>
  );
}

function BusinessEditor({
  business,
  categories,
  products,
  onSave,
  onDelete,
  accessToken,
  onRefresh,
  onRefreshProducts,
}: {
  business: Business | null;
  categories: Category[];
  products: Product[];
  onSave: (payload: BusinessPayload, businessId: number | null) => Promise<void>;
  onDelete?: () => Promise<void>;
  accessToken: string;
  onRefresh: () => Promise<void>;
  onRefreshProducts: (businessId: number) => Promise<void>;
}) {
  const [form, setForm] = useState<BusinessPayload>(EMPTY_BUSINESS);
  const [serviceName, setServiceName] = useState("");
  const [serviceDescription, setServiceDescription] = useState("");
  const [serviceEdits, setServiceEdits] = useState<
    Record<number, { name: string; description: string }>
  >({});
  const [contact, setContact] = useState({
    phone: "",
    whatsapp: "",
    email: "",
    website: "",
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [productForm, setProductForm] = useState<ProductPayload>({
    category_id: 0,
    name: "",
    description: null,
    price: null,
  });

  useEffect(() => {
    setForm(
      business
        ? {
            category_id: business.category_id,
          category_ids: business.category_ids?.length
            ? business.category_ids
            : [business.category_id],
            name: business.name,
            description: business.description,
            state: business.state,
            city: business.city,
            location: business.location,
            address: business.address,
            website_url: business.website_url,
          }
        : EMPTY_BUSINESS,
    );
    setContact({
      phone: business?.contacts[0]?.phone ?? "",
      whatsapp: business?.contacts[0]?.whatsapp ?? "",
      email: business?.contacts[0]?.email ?? "",
      website: business?.contacts[0]?.website ?? "",
    });
    setProductForm({
      category_id:
        business?.category_ids?.[0] ?? business?.category_id ?? 0,
      name: "",
      description: null,
      price: null,
    });
    setServiceEdits(
      Object.fromEntries(
        (business?.services ?? []).map((service) => [
          service.id,
          { name: service.name, description: service.description ?? "" },
        ]),
      ),
    );
  }, [business]);

  async function submitProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSuccess("");
    if (form.category_ids.length === 0) {
      setError("Choose at least one category.");
      return;
    }
    setSaving(true);
    try {
      await onSave(form, business?.id ?? null);
      setSuccess("Business profile saved.");
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not save profile.");
    } finally {
      setSaving(false);
    }
  }

  async function submitContact(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSuccess("");
    if (!business) return;
    const payload = {
      phone: nullable(contact.phone),
      whatsapp: nullable(contact.whatsapp),
      email: nullable(contact.email),
      website: nullable(contact.website),
    };
    if (!business.contacts[0] && !Object.values(payload).some(Boolean)) {
      setError("Add at least one contact method.");
      return;
    }
    setSaving(true);
    try {
      await saveContact(
        business.id,
        business.contacts[0]?.id ?? null,
        payload,
        accessToken,
      );
      await onRefresh();
      setSuccess("Contact information saved.");
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not save contact details.");
    } finally {
      setSaving(false);
    }
  }

  async function addService(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!business || !serviceName.trim()) return;
    setError("");
    try {
      await createService(
        business.id,
        { name: serviceName.trim(), description: nullable(serviceDescription) },
        accessToken,
      );
      setServiceName("");
      setServiceDescription("");
      await onRefresh();
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not add service.");
    }
  }

  async function removeService(serviceId: number) {
    if (!business) return;
    try {
      await deleteService(business.id, serviceId, accessToken);
      await onRefresh();
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not remove service.");
    }
  }

  async function saveService(
    event: FormEvent<HTMLFormElement>,
    serviceId: number,
  ) {
    event.preventDefault();
    if (!business) return;
    const values = serviceEdits[serviceId];
    if (!values?.name.trim()) return;
    try {
      await updateService(
        business.id,
        serviceId,
        { name: values.name.trim(), description: nullable(values.description) },
        accessToken,
      );
      await onRefresh();
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not update service.");
    }
  }

  async function uploadImage(file?: File) {
    if (!business || !file) return;
    setError("");
    try {
      await uploadBusinessImage(business.id, file, accessToken);
      await onRefresh();
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not upload image.");
    }
  }

  async function removeImage(imageId: number) {
    if (!business) return;
    try {
      await deleteBusinessImage(business.id, imageId, accessToken);
      await onRefresh();
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not remove image.");
    }
  }

  async function addProduct(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!business || !productForm.category_id) return;
    setError("");
    try {
      await createBusinessProduct(business.id, productForm, accessToken);
      setProductForm({
        ...productForm,
        name: "",
        description: null,
        price: null,
      });
      await onRefreshProducts(business.id);
      setSuccess("Product added.");
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not add product.");
    }
  }

  async function removeProduct(productId: number) {
    if (!business) return;
    setError("");
    try {
      await deleteBusinessProduct(business.id, productId, accessToken);
      await onRefreshProducts(business.id);
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not remove product.");
    }
  }

  return (
    <div className="editor-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">{business ? "BUSINESS PROFILE" : "GET STARTED"}</p>
            <h2>{business ? "Profile details" : "Create a business profile"}</h2>
          </div>
          {business?.verification_status === "approved" && (
            <Link className="button button-outline small" to={`/businesses/${business.id}`}>
              View public profile
            </Link>
          )}
        </div>
        <form className="form-grid" onSubmit={submitProfile}>
          <label className="filter-field">
            <span>Business name</span>
            <input
              required
              maxLength={255}
              value={form.name}
              onChange={(event) => setForm({ ...form, name: event.target.value })}
            />
          </label>
          <label className="filter-field">
            <span>Categories</span>
            <select
              multiple
              required
              size={Math.min(Math.max(categories.length, 4), 8)}
              value={form.category_ids.map(String)}
              onChange={(event) => {
                const categoryIds = Array.from(
                  event.currentTarget.selectedOptions,
                  (option) => Number(option.value),
                );
                setForm({
                  ...form,
                  category_ids: categoryIds,
                  category_id: categoryIds.includes(form.category_id)
                    ? form.category_id
                    : categoryIds[0] ?? 0,
                });
              }}
            >
              <CategoryOptions categories={categories} />
            </select>
            <span className="muted-copy">Select all categories that fit your business.</span>
          </label>
          <NigeriaLocationFields
            city={form.city ?? ""}
            state={form.state ?? ""}
            onChange={(state, city) =>
              setForm({
                ...form,
                state: nullable(state),
                city: nullable(city),
              })
            }
          />
          <label className="filter-field">
            <span>Neighborhood or area</span>
            <input
              maxLength={255}
              placeholder="Optional local area"
              value={form.location ?? ""}
              onChange={(event) => setForm({ ...form, location: nullable(event.target.value) })}
            />
          </label>
          <label className="filter-field">
            <span>Address</span>
            <input
              value={form.address ?? ""}
              onChange={(event) => setForm({ ...form, address: nullable(event.target.value) })}
            />
          </label>
          <label className="filter-field form-span">
            <span>Website URL</span>
            <input
              type="url"
              placeholder="https://example.com"
              value={form.website_url ?? ""}
              onChange={(event) => setForm({ ...form, website_url: nullable(event.target.value) })}
            />
          </label>
          <label className="filter-field form-span">
            <span>Description</span>
            <textarea
              rows={4}
              value={form.description ?? ""}
              onChange={(event) => setForm({ ...form, description: nullable(event.target.value) })}
            />
          </label>
          <div className="form-span form-actions">
            <button className="button button-primary" disabled={saving}>
              {saving ? "Saving…" : "Save profile"}
            </button>
            {onDelete && (
              <button className="button button-danger" type="button" onClick={onDelete}>
                Delete business
              </button>
            )}
          </div>
        </form>
        {error && <p className="error-message" role="alert">{error}</p>}
        {success && <p className="success-message" role="status">{success}</p>}
      </section>

      {business && (
        <>
          <section className="panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">MARKETPLACE</p>
                <h2>Products</h2>
              </div>
            </div>
            {products.length ? (
              <ul className="managed-list">
                {products.map((product) => (
                  <li className="service-edit-row" key={product.id}>
                    <span>
                      <strong>{product.name}</strong>
                      <span className="table-subtitle">
                        {categories.find((category) => category.id === product.category_id)?.name ?? "Category"}
                        {product.price !== null ? ` - ${product.price}` : ""}
                      </span>
                    </span>
                    <button
                      className="button button-quiet small"
                      type="button"
                      onClick={() => void removeProduct(product.id)}
                    >
                      Remove
                    </button>
                  </li>
                ))}
              </ul>
            ) : <p className="muted-copy">No products listed yet.</p>}
            <form className="inline-form" onSubmit={(event) => void addProduct(event)}>
              <label className="filter-field">
                <span>Product name</span>
                <input
                  required
                  maxLength={255}
                  value={productForm.name}
                  onChange={(event) => setProductForm({ ...productForm, name: event.target.value })}
                />
              </label>
              <label className="filter-field">
                <span>Category</span>
                <select
                  required
                  value={productForm.category_id || ""}
                  onChange={(event) =>
                    setProductForm({ ...productForm, category_id: Number(event.target.value) })
                  }
                >
                  <option value="">Choose category</option>
                  {categories
                    .filter((category) => {
                      const assigned = new Set(
                        business.category_ids?.length
                          ? business.category_ids
                          : [business.category_id],
                      );
                      return assigned.has(category.id) || (
                        category.parent_id !== null && assigned.has(category.parent_id)
                      );
                    })
                    .map((category) => (
                      <option key={category.id} value={category.id}>
                        {category.parent_id === null ? "" : "- "}
                        {category.name}
                      </option>
                    ))}
                </select>
              </label>
              <label className="filter-field">
                <span>Price (optional)</span>
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  value={productForm.price ?? ""}
                  onChange={(event) =>
                    setProductForm({
                      ...productForm,
                      price: event.target.value || null,
                    })
                  }
                />
              </label>
              <label className="filter-field">
                <span>Description</span>
                <input
                  value={productForm.description ?? ""}
                  onChange={(event) =>
                    setProductForm({
                      ...productForm,
                      description: nullable(event.target.value),
                    })
                  }
                />
              </label>
              <button className="button button-outline">Add product</button>
            </form>
          </section>

          <section className="panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">CONTACT DETAILS</p>
                <h2>Ways to reach you</h2>
              </div>
            </div>
            <form className="form-grid" onSubmit={submitContact}>
              <label className="filter-field">
                <span>Phone</span>
                <input value={contact.phone} onChange={(event) => setContact({ ...contact, phone: event.target.value })} />
              </label>
              <label className="filter-field">
                <span>WhatsApp number</span>
                <input value={contact.whatsapp} onChange={(event) => setContact({ ...contact, whatsapp: event.target.value })} />
              </label>
              <label className="filter-field">
                <span>Email</span>
                <input type="email" value={contact.email} onChange={(event) => setContact({ ...contact, email: event.target.value })} />
              </label>
              <label className="filter-field">
                <span>Contact website</span>
                <input type="url" value={contact.website} onChange={(event) => setContact({ ...contact, website: event.target.value })} />
              </label>
              <div className="form-span form-actions">
                <button className="button button-primary" disabled={saving}>Save contact details</button>
                {business.contacts[0] && (
                  <button
                    className="button button-quiet"
                    type="button"
                    onClick={async () => {
                      try {
                        await deleteContact(business.id, business.contacts[0].id, accessToken);
                        setContact({ phone: "", whatsapp: "", email: "", website: "" });
                        await onRefresh();
                      } catch (reason: unknown) {
                        setError(reason instanceof Error ? reason.message : "Could not remove contact details.");
                      }
                    }}
                  >
                    Remove contact details
                  </button>
                )}
              </div>
            </form>
          </section>

          <section className="panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">WHAT YOU OFFER</p>
                <h2>Services</h2>
              </div>
            </div>
            {business.services.length ? (
              <ul className="managed-list">
                {business.services.map((service) => (
                  <li key={service.id}>
                    <form
                      className="service-edit-row"
                      onSubmit={(event) => void saveService(event, service.id)}
                    >
                      <input
                        aria-label="Service name"
                        required
                        value={serviceEdits[service.id]?.name ?? service.name}
                        onChange={(event) =>
                          setServiceEdits((current) => ({
                            ...current,
                            [service.id]: {
                              ...current[service.id],
                              name: event.target.value,
                              description:
                                current[service.id]?.description ??
                                service.description ??
                                "",
                            },
                          }))
                        }
                      />
                      <input
                        aria-label="Service description"
                        value={
                          serviceEdits[service.id]?.description ??
                          service.description ??
                          ""
                        }
                        onChange={(event) =>
                          setServiceEdits((current) => ({
                            ...current,
                            [service.id]: {
                              ...current[service.id],
                              name:
                                current[service.id]?.name ?? service.name,
                              description: event.target.value,
                            },
                          }))
                        }
                      />
                      <button className="button button-outline small">Save</button>
                      <button
                        className="button button-quiet small"
                        type="button"
                        onClick={() => void removeService(service.id)}
                      >
                        Remove
                      </button>
                    </form>
                  </li>
                ))}
              </ul>
            ) : <p className="muted-copy">No services added yet.</p>}
            <form className="inline-form" onSubmit={addService}>
              <label className="filter-field">
                <span>Service name</span>
                <input required value={serviceName} onChange={(event) => setServiceName(event.target.value)} />
              </label>
              <label className="filter-field">
                <span>Description</span>
                <input value={serviceDescription} onChange={(event) => setServiceDescription(event.target.value)} />
              </label>
              <button className="button button-outline">Add service</button>
            </form>
          </section>

          <section className="panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">SHOWCASE YOUR WORK</p>
                <h2>Images</h2>
              </div>
              <label className="button button-outline small upload-button">
                Upload image
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  onChange={(event) => {
                    void uploadImage(event.target.files?.[0]);
                    event.target.value = "";
                  }}
                />
              </label>
            </div>
            {business.images.length ? (
              <div className="managed-images">
                {business.images.map((image) => (
                  <div className="managed-image" key={image.id}>
                    <img src={getMediaUrl(image.image_url)} alt={business.name} />
                    <button className="button button-danger small" type="button" onClick={() => void removeImage(image.id)}>Remove</button>
                  </div>
                ))}
              </div>
            ) : <p className="muted-copy">Add a JPEG, PNG, or WebP image up to 5 MB.</p>}
          </section>
          <section className="status-note">
            <strong>Verification status:</strong> {business.verification_status}
            {business.verification_status !== "approved" && (
              <span> Your profile becomes visible after admin approval.</span>
            )}
          </section>
        </>
      )}
    </div>
  );
}
