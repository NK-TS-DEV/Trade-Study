import { useEffect, useState } from "react";
import { useSearchParams, Link } from "react-router-dom";

export default function VerifyEmail() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token");

  const [status, setStatus] = useState("loading"); // loading, success, error
  const [errorMessage, setErrorMessage] = useState("");

  const API_URL = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

  useEffect(() => {
    if (!token) {
      setStatus("error");
      setErrorMessage("Токен підтвердження відсутній у посиланні.");
      return;
    }

    const verifyToken = async () => {
      try {
        const response = await fetch(`${API_URL}/api/v1/auth/verify-email?token=${token}`, {
          method: "GET",
          headers: {
            "Content-Type": "application/json",
          },
        });

        const data = await response.json();

        if (!response.ok) {
          throw new Error(data.detail || "Помилка підтвердження пошти");
        }

        setStatus("success");
      } catch (err) {
        setStatus("error");
        setErrorMessage(err.message);
      }
    };

    verifyToken();
  }, [token, API_URL]);

  return (
    <div style={{ maxWidth: "400px", margin: "4rem auto", textAlign: "center", fontFamily: "sans-serif" }}>
      <h2>Підтвердження пошти</h2>

      {status === "loading" && <p>⏳ Перевіряємо ваш токен, зачекайте...</p>}

      {status === "success" && (
        <div>
          <p style={{ color: "green", fontWeight: "bold" }}>✅ Пошту успішно підтверджено!</p>
          <p>Тепер ви можете увійти до свого акаунта.</p>
          <Link to="/login" style={{ display: "inline-block", marginTop: "1rem", padding: "10px 20px", background: "#007BFF", color: "#fff", textDecoration: "none", borderRadius: "4px" }}>
            Перейти до входу
          </Link>
        </div>
      )}

      {status === "error" && (
        <div>
          <p style={{ color: "red" }}>❌ Помилка: {errorMessage}</p>
          <Link to="/register" style={{ display: "inline-block", marginTop: "1rem", color: "#007BFF" }}>
            Спробувати зареєструватися знову
          </Link>
        </div>
      )}
    </div>
  );
}