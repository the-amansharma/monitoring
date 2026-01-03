import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import Login from "./Login";
import "./index.css";
import api from "./utils/api";

const apiBase = import.meta.env.VITE_API_URL || "http://localhost:5000/api";

function Root() {
  const [loggedIn, setLoggedIn] = useState(false);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    const checkAuth = async () => {
      const token = localStorage.getItem("access_token");
      const storedLogin = localStorage.getItem("loggedIn") === "true";

      if (token && storedLogin) {
        try {
          // Verify token is still valid
          const response = await api.get("/auth/me");
          if (response.data.success) {
            // Set default auth header
            api.defaults.headers.common['Authorization'] = `Bearer ${token}`;
            setLoggedIn(true);
          } else {
            localStorage.clear();
          }
        } catch (error) {
          // Token invalid, clear storage
          localStorage.clear();
        }
      }
      setChecking(false);
    };

    checkAuth();
  }, []);

  const handleLogin = () => {
    const token = localStorage.getItem("access_token");
    if (token) {
      api.defaults.headers.common['Authorization'] = `Bearer ${token}`;
    }
    setLoggedIn(true);
  };

  const handleLogout = () => {
    localStorage.clear();
    delete api.defaults.headers.common['Authorization'];
    setLoggedIn(false);
  };

  if (checking) {
    return (
      <div className="flex justify-center items-center min-h-screen">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  return loggedIn ? (
    <App apiBase={apiBase} onLogout={handleLogout} />
  ) : (
    <Login onLogin={handleLogin} apiBase={apiBase} />
  );
}

createRoot(document.getElementById("root")).render(<Root />);
