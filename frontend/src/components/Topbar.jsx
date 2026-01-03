import React, { useState, useEffect } from "react";
import Cookies from "js-cookie";
import { FaBell, FaBellSlash, FaCog, FaPlus, FaSync, FaServer } from "react-icons/fa";

export default function Topbar({ onAddClick, onRefresh, lastRefresh, children }) {
  const [showSettings, setShowSettings] = useState(false);
  const [phone, setPhone] = useState("");
  const [notificationsEnabled, setNotificationsEnabled] = useState(
    Cookies.get("notificationsEnabled") === "true"
  );
  const [currentTime, setCurrentTime] = useState(new Date());

  // Update current time every second
  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentTime(new Date());
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  // Load saved phone and notifications state from cookies
  useEffect(() => {
    const savedPhone = Cookies.get("notificationPhone") || "";
    setPhone(savedPhone);
    const savedNotify = Cookies.get("notificationsEnabled") === "true";
    setNotificationsEnabled(savedNotify);
  }, []);

  const savePhoneAndToggle = () => {
    const sanitized = phone.replace(/\D/g, "");
    if (!sanitized || sanitized.length < 7 || sanitized.length > 15) {
      alert("⚠️ Enter a valid phone number (7-15 digits).");
      return;
    }

    Cookies.set("notificationPhone", sanitized, { expires: 30 });
    const newState = !notificationsEnabled;
    setNotificationsEnabled(newState);
    Cookies.set("notificationsEnabled", newState.toString(), { expires: 30 });
    setShowSettings(false);
    alert(`📱 Global Notifications ${newState ? "enabled" : "disabled"} for ${sanitized}`);
  };

  const formatTime = (date) => {
    return date.toLocaleTimeString("en-US", {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: true,
    });
  };

  const formatDate = (date) => {
    return date.toLocaleDateString("en-US", {
      weekday: "short",
      month: "short",
      day: "numeric",
    });
  };

  const formatLastRefresh = (timestamp) => {
    if (!timestamp) return "Never";
    try {
      const date = new Date(timestamp);
      const now = new Date();
      const diffMs = now - date;
      const diffSecs = Math.floor(diffMs / 1000);
      
      if (diffSecs < 10) return "Just now";
      if (diffSecs < 60) return `${diffSecs}s ago`;
      const diffMins = Math.floor(diffSecs / 60);
      if (diffMins < 60) return `${diffMins}m ago`;
      const diffHours = Math.floor(diffMins / 60);
      if (diffHours < 24) return `${diffHours}h ago`;
      return date.toLocaleString("en-US", {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch {
      return "Unknown";
    }
  };

  return (
    <div className="bg-gradient-to-r from-blue-600 to-blue-700 text-white shadow-lg mb-4 md:mb-6 sticky top-0 z-50 rounded-lg">
      <div className="px-3 md:px-6 py-3 md:py-4">
        <div className="flex flex-col sm:flex-row sm:justify-between sm:items-center gap-3">
          {/* Left: Title and Time */}
          <div className="flex items-center gap-2 md:gap-3 lg:gap-6 flex-1 min-w-0">
            <div className="flex items-center gap-2 min-w-0">
              <div className="p-1.5 md:p-2 bg-white/20 rounded-lg backdrop-blur-sm flex-shrink-0">
                <FaServer className="text-lg md:text-xl" />
              </div>
              <h1 className="text-base md:text-lg lg:text-2xl font-bold truncate">Website Monitor</h1>
            </div>
            <div className="hidden lg:flex items-center gap-4 text-sm flex-shrink-0">
              <div className="bg-white/20 px-3 py-1.5 rounded-lg backdrop-blur-sm">
                <div className="font-semibold">{formatTime(currentTime)}</div>
                <div className="text-xs opacity-90">{formatDate(currentTime)}</div>
              </div>
            </div>
          </div>

          {/* Right: Actions */}
          <div className="flex items-center gap-2 flex-shrink-0">
            <div className="hidden md:block">
              {children}
            </div>

            {/* Refresh Button */}
            {onRefresh && (
              <button
                onClick={onRefresh}
                className="p-2 md:px-4 md:py-2 bg-white/20 hover:bg-white/30 rounded-lg flex items-center gap-2 transition-colors backdrop-blur-sm"
                title="Refresh data"
              >
                <FaSync className="text-sm" />
                <span className="hidden lg:inline">Refresh</span>
              </button>
            )}

            {/* Notification Settings */}
            <div className="relative">
              <button
                onClick={() => setShowSettings(!showSettings)}
                className={`p-2 md:px-4 md:py-2 rounded-lg flex items-center gap-2 transition-colors backdrop-blur-sm ${
                  notificationsEnabled
                    ? "bg-yellow-500/90 hover:bg-yellow-500 text-white"
                    : "bg-white/20 hover:bg-white/30"
                }`}
                title="Notification settings"
              >
                {notificationsEnabled ? (
                  <FaBell className="text-sm" />
                ) : (
                  <FaBellSlash className="text-sm" />
                )}
                <span className="hidden lg:inline">
                  {notificationsEnabled ? "ON" : "OFF"}
                </span>
              </button>

              {showSettings && (
                <div className="absolute top-12 right-0 bg-white text-gray-900 p-4 rounded-lg shadow-xl z-50 w-64 max-w-[calc(100vw-2rem)]">
                  <div className="flex items-center gap-2 mb-3">
                    <FaCog />
                    <h3 className="font-semibold">Notification Settings</h3>
                  </div>
                  <input
                    type="tel"
                    placeholder="Enter Mobile Number"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    className="border border-gray-300 px-3 py-2 rounded w-full mb-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                  <button
                    onClick={savePhoneAndToggle}
                    className={`w-full px-4 py-2 rounded-lg text-white font-medium transition-colors ${
                      notificationsEnabled
                        ? "bg-red-500 hover:bg-red-600"
                        : "bg-green-600 hover:bg-green-700"
                    }`}
                  >
                    {notificationsEnabled ? "Disable Notifications" : "Enable Notifications"}
                  </button>
                </div>
              )}
            </div>

            {/* Add Website Button */}
            <button
              onClick={onAddClick}
              className="p-2 md:px-4 md:py-2 bg-white text-blue-600 rounded-lg flex items-center gap-2 font-semibold hover:bg-gray-100 transition-colors shadow-sm"
            >
              <FaPlus />
              <span className="hidden md:inline">Add Website</span>
            </button>
          </div>
        </div>

        {/* Mobile Time Display */}
        <div className="lg:hidden mt-3 flex items-center gap-2 text-xs sm:text-sm">
          <div className="bg-white/20 px-2 md:px-3 py-1 md:py-1.5 rounded-lg backdrop-blur-sm flex-1 min-w-0">
            <div className="font-semibold truncate">{formatTime(currentTime)}</div>
            <div className="text-xs opacity-90 hidden sm:block">{formatDate(currentTime)}</div>
          </div>
        </div>
        
        {/* Mobile Controls */}
        <div className="md:hidden mt-3">
          {children}
        </div>
      </div>
    </div>
  );
}
