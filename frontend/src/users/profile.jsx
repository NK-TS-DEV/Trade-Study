import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

function formatApiError(detail, fallback) {
  if (!detail) return fallback;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg || JSON.stringify(item)).join("; ");
  }
  return JSON.stringify(detail);
}

export default function Profile() {
  const navigate = useNavigate();
  const API_URL = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

  const [user, setUser] = useState(null);
  const [loadingUser, setLoadingUser] = useState(true);
  const [pageError, setPageError] = useState(null);

  const [passwordForm, setPasswordForm] = useState({
    old_password: "",
    new_password: "",
    confirm_password: "",
  });
  const [changingPassword, setChangingPassword] = useState(false);
  const [pwMessage, setPwMessage] = useState(null);
  const [pwError, setPwError] = useState(null);

  const clearAuthAndRedirect = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    navigate("/login", { replace: true });
  };

  useEffect(() => {
    const token = localStorage.getItem("access_token");
    if (!token) {
      navigate("/login", { replace: true });
      return;
    }

    let cancelled = false;

    async function fetchMe() {
      setLoadingUser(true);
      setPageError(null);

      try {
        const response = await fetch(`${API_URL}/api/v1/users/me`, {
          method: "GET",
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });

        if (response.status === 401) {
          if (!cancelled) clearAuthAndRedirect();
          return;
        }

        const data = await response.json();
        if (!response.ok) {
          throw new Error(formatApiError(data.detail, "Failed to load profile"));
        }

        if (!cancelled) {
          setUser(data);
        }
      } catch (err) {
        if (!cancelled) {
          setPageError(err.message);
        }
      } finally {
        if (!cancelled) {
          setLoadingUser(false);
        }
      }
    }

    fetchMe();

    return () => {
      cancelled = true;
    };
  }, [API_URL, navigate]);

  const handlePasswordChange = (e) => {
    setPasswordForm({ ...passwordForm, [e.target.name]: e.target.value });
  };

  const handleChangePasswordSubmit = async (e) => {
    e.preventDefault();
    setPwMessage(null);
    setPwError(null);

    if (passwordForm.new_password !== passwordForm.confirm_password) {
      setPwError("New passwords do not match");
      return;
    }

    const token = localStorage.getItem("access_token");
    if (!token) {
      clearAuthAndRedirect();
      return;
    }

    setChangingPassword(true);

    try {
      const response = await fetch(`${API_URL}/api/v1/auth/change-password`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(passwordForm),
      });

      if (response.status === 401) {
        clearAuthAndRedirect();
        return;
      }

      const data = await response.json();
      if (!response.ok) {
        throw new Error(formatApiError(data.detail, "Failed to change password"));
      }

      setPwMessage(data.detail || "Password successfully changed");
      setPasswordForm({
        old_password: "",
        new_password: "",
        confirm_password: "",
      });
    } catch (err) {
      setPwError(err.message);
    } finally {
      setChangingPassword(false);
    }
  };

  const handleLogout = async () => {
    const token = localStorage.getItem("access_token");
    try {
      if (token) {
        await fetch(`${API_URL}/api/v1/auth/logout`, {
          method: "POST",
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });
      }
    } catch {
      // Игнорируем ошибку сети при выходе и чистим токены
    } finally {
      clearAuthAndRedirect();
    }
  };

  if (loadingUser) {
    return <div className="page-container">Loading profile...</div>;
  }

  return (
    <div className="page-container">
      <div className="card">
        <div className="page-header">
          <h2>User Profile</h2>
          <div className="header-actions">
            <button
                type="button"
                className="btn btn--primary btn--sm"
                disabled
                title="Coming soon"
            >
              Top 100 Coins
            </button>
            <button
                type="button"
                className="btn btn--danger btn--sm"
                onClick={handleLogout}
            >
              Logout
            </button>
          </div>
        </div>

        {pageError && <div className="alert alert--error">{pageError}</div>}

        {user && (
            <div className="info-list">
              <div className="info-row">
              <span className="info-label">ID</span>
              <span className="info-value mono">#{user.id}</span>
            </div>
            <div className="info-row">
              <span className="info-label">Name</span>
              <span className="info-value">{user.name}</span>
            </div>
            <div className="info-row">
              <span className="info-label">Email</span>
              <span className="info-value">{user.email}</span>
            </div>
            <div className="info-row">
              <span className="info-label">Status</span>
              <span className={`badge ${user.is_active ? "badge--active" : "badge--inactive"}`}>
                {user.is_active ? "Verified" : "Not verified"}
              </span>
            </div>
          </div>
        )}

        <hr className="divider" />

        <h3>Change Password</h3>

        {pwMessage && <div className="alert alert--success">{pwMessage}</div>}
        {pwError && <div className="alert alert--error">{pwError}</div>}

        <form onSubmit={handleChangePasswordSubmit}>
          <div className="form-group">
            <label className="form-label">Current Password</label>
            <input
              type="password"
              name="old_password"
              className="form-input"
              value={passwordForm.old_password}
              onChange={handlePasswordChange}
              required
            />
          </div>

          <div className="form-group">
            <label className="form-label">New Password</label>
            <input
              type="password"
              name="new_password"
              className="form-input"
              value={passwordForm.new_password}
              onChange={handlePasswordChange}
              minLength={8}
              maxLength={24}
              required
            />
          </div>

          <div className="form-group">
            <label className="form-label">Confirm New Password</label>
            <input
              type="password"
              name="confirm_password"
              className="form-input"
              value={passwordForm.confirm_password}
              onChange={handlePasswordChange}
              minLength={8}
              maxLength={24}
              required
            />
          </div>

          <button
            type="submit"
            className="btn btn--primary btn--full"
            disabled={changingPassword}
          >
            {changingPassword ? "Saving..." : "Update Password"}
          </button>
        </form>
      </div>
    </div>
  );
}
