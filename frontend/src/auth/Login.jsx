import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

function formatApiError(detail, fallback) {
  if (!detail) return fallback;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg || JSON.stringify(item)).join("; ");
  }
  return JSON.stringify(detail);
}

export default function Login() {
  const [formData, setFormData] = useState({
    email: "",
    password: "",
  });

  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);
  const [resending, setResending] = useState(false);

  const navigate = useNavigate();
  const API_URL = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleResendVerification = async () => {
    if (!formData.email.trim()) {
      setError("Please enter your email address first.");
      return;
    }

    setResending(true);
    setError(null);
    setMessage(null);

    try {
      const response = await fetch(`${API_URL}/api/v1/auth/resend-verification`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ email: formData.email.trim() }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(formatApiError(data.detail, "Failed to resend verification email"));
      }

      setMessage(data.message || "If the email exists, a verification link has been sent.");
    } catch (err) {
      setError(err.message);
    } finally {
      setResending(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setMessage(null);
    setError(null);

    const bodyData = new URLSearchParams();
    bodyData.append("username", formData.email.trim());
    bodyData.append("password", formData.password);

    try {
      const response = await fetch(`${API_URL}/api/v1/auth/login`, {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
        },
        body: bodyData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(formatApiError(data.detail, "Incorrect email or password"));
      }

      localStorage.setItem("access_token", data.access_token);
      localStorage.setItem("refresh_token", data.refresh_token);

      setMessage("Successful login! Redirecting to profile...");

      setTimeout(() => {
        navigate("/profile", { replace: true });
      }, 600);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const isAccountDisabled =
    error && (error.includes("disabled") || error.includes("not verified"));

  return (
    <div style={{ maxWidth: "400px", margin: "2rem auto" }}>
      <h2>Login</h2>

      {message && <p style={{ color: "green" }}>{message}</p>}
      {error && (
        <div style={{ color: "red", marginBottom: "1rem" }}>
          <p>{error}</p>
          {isAccountDisabled && (
            <button
              type="button"
              onClick={handleResendVerification}
              disabled={resending}
              style={{
                marginTop: "8px",
                padding: "6px 12px",
                backgroundColor: "#007BFF",
                color: "white",
                border: "none",
                borderRadius: "4px",
                cursor: "pointer",
              }}
            >
              {resending ? "Sending..." : "Resend verification email"}
            </button>
          )}
        </div>
      )}

      <form onSubmit={handleSubmit}>
        <div style={{ marginBottom: "1rem" }}>
          <label>Email:</label>
          <input
            type="email"
            name="email"
            value={formData.email}
            onChange={handleChange}
            required
            style={{ width: "100%", padding: "8px" }}
          />
        </div>

        <div style={{ marginBottom: "1rem" }}>
          <label>Password:</label>
          <input
            type="password"
            name="password"
            value={formData.password}
            onChange={handleChange}
            required
            style={{ width: "100%", padding: "8px" }}
          />
        </div>

        <button type="submit" disabled={loading} style={{ padding: "10px 20px" }}>
          {loading ? "Logging in..." : "Login"}
        </button>
      </form>

      <p style={{ marginTop: "1rem" }}>
        Don&apos;t have an account? <Link to="/register">Sign up</Link>
      </p>
    </div>
  );
}
