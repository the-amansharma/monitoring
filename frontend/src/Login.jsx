import React, { useState } from "react";
import axios from "axios";
import { toast } from "react-toastify";

const API = import.meta.env.VITE_API_URL || "http://localhost:5000/api";

export default function Login({ onLogin }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [showRegister, setShowRegister] = useState(false);
  const [email, setEmail] = useState("");

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    
    try {
      const res = await axios.post(`${API}/auth/login`, { username, password });
      if (res.data.success) {
        // Store tokens
        localStorage.setItem("access_token", res.data.access_token);
        localStorage.setItem("refresh_token", res.data.refresh_token);
        localStorage.setItem("user", JSON.stringify(res.data.user));
        localStorage.setItem("loggedIn", "true");
        
        // Set default authorization header for future requests
        axios.defaults.headers.common['Authorization'] = `Bearer ${res.data.access_token}`;
        
        toast.success("Login successful!");
        onLogin();
      } else {
        toast.error(res.data.message || "Invalid credentials");
      }
    } catch (err) {
      console.error("Login error:", err);
      const errorMsg = err.response?.data?.message || "Login failed. Please try again.";
      toast.error(errorMsg);
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setLoading(true);
    
    try {
      const res = await axios.post(`${API}/auth/register`, { username, password, email });
      if (res.data.success) {
        toast.success("Registration successful! Please login.");
        setShowRegister(false);
        setPassword("");
        setEmail("");
      } else {
        toast.error(res.data.message || "Registration failed");
      }
    } catch (err) {
      console.error("Registration error:", err);
      const errorMsg = err.response?.data?.message || "Registration failed. Please try again.";
      toast.error(errorMsg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex justify-center items-center min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 p-4">
      <form
        onSubmit={handleLogin}
        className="bg-white shadow-xl rounded-xl md:rounded-2xl p-6 md:p-10 w-full max-w-md flex flex-col"
      >
        <div className="text-center mb-6 md:mb-8">
          <h1 className="text-3xl md:text-4xl font-extrabold text-gray-800 mb-2">
            Web Monitor
          </h1>
          <p className="text-gray-600 text-sm">Monitor your websites with ease</p>
        </div>

        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Username
            </label>
            <input
              type="text"
              placeholder="Enter your username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full border border-gray-300 rounded-lg p-3 focus:outline-none focus:ring-2 focus:ring-blue-500 transition"
              required
              disabled={loading}
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Password
            </label>
            <input
              type="password"
              placeholder="Enter your password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full border border-gray-300 rounded-lg p-3 focus:outline-none focus:ring-2 focus:ring-blue-500 transition"
              required
              disabled={loading}
            />
          </div>
        </div>

        {showRegister && (
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Email (Optional)
            </label>
            <input
              type="email"
              placeholder="Enter your email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full border border-gray-300 rounded-lg p-3 focus:outline-none focus:ring-2 focus:ring-blue-500 transition mb-4"
              disabled={loading}
            />
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          onClick={showRegister ? handleRegister : undefined}
          className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 disabled:cursor-not-allowed transition text-white font-semibold py-3 rounded-lg shadow-sm mt-6 flex items-center justify-center gap-2"
        >
          {loading && (
            <span className="w-5 h-5 border-4 border-white border-t-transparent rounded-full animate-spin"></span>
          )}
          {loading 
            ? (showRegister ? "Registering..." : "Logging in...") 
            : (showRegister ? "Register" : "Log In")}
        </button>
        
        <p className="text-center text-gray-400 mt-6 text-sm">
          {showRegister ? (
            <>
              Already have an account?{" "}
              <button
                type="button"
                onClick={() => setShowRegister(false)}
                className="text-blue-600 hover:underline"
              >
                Log in
              </button>
            </>
          ) : (
            <>
              Don't have an account?{" "}
              <button
                type="button"
                onClick={() => setShowRegister(true)}
                className="text-blue-600 hover:underline"
              >
                Register
              </button>
            </>
          )}
        </p>
        <p className="text-gray-400 text-xs mt-4 text-center">
          © {new Date().getFullYear()} Web Monitor
        </p>
      </form>
    </div>
  );
}
