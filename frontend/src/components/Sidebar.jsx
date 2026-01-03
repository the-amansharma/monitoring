import React, { useEffect } from "react";
import { FaHome, FaSignOutAlt, FaArrowLeft, FaArrowRight, FaChartLine } from "react-icons/fa";
import Cookies from "js-cookie";

export default function Sidebar({ collapsed, setCollapsed, tab, setTab, onClose }) {
  const menuItems = [
    { title: "Dashboard", icon: <FaHome />, id: "Dashboard" },
    { title: "Logout", icon: <FaSignOutAlt />, id: "Logout" },
  ];

  // Persist collapsed state in localStorage
  useEffect(() => {
    const saved = localStorage.getItem("sidebarCollapsed");
    if (saved !== null) setCollapsed(saved === "true");
  }, [setCollapsed]);

  const toggleCollapsed = () => {
    const newState = !collapsed;
    setCollapsed(newState);
    localStorage.setItem("sidebarCollapsed", newState.toString());
  };

  // Logout handler
  const handleLogout = () => {
    Object.keys(Cookies.get()).forEach((cookie) => {
      Cookies.remove(cookie);
    });
    localStorage.setItem("loggedIn", "false");
    localStorage.removeItem("sidebarCollapsed");
    localStorage.clear();
    window.location.reload();
  };

  return (
    <aside
      className={`${
        collapsed ? "w-16 md:w-20" : "w-64"
      } fixed h-full transition-all duration-300 flex flex-col bg-gradient-to-b from-gray-900 to-gray-800 text-white shadow-2xl z-40`}
      style={{ height: '100vh' }}
    >
      {/* Logo/Header */}
      <div className="p-4 border-b border-gray-700">
        {!collapsed && (
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
              <FaChartLine />
            </div>
            <span className="font-bold text-lg">Monitor</span>
          </div>
        )}
        {collapsed && (
          <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center mx-auto">
            <FaChartLine />
          </div>
        )}
      </div>

      {/* Collapse button */}
      <button
        className="absolute top-4 right-0 transform translate-x-1/2 w-8 h-8 bg-gray-700 hover:bg-gray-600 rounded-full flex items-center justify-center transition-colors shadow-lg z-50"
        onClick={toggleCollapsed}
        title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
      >
        {collapsed ? <FaArrowRight size={14} /> : <FaArrowLeft size={14} />}
      </button>

      {/* Menu Items */}
      <nav className="flex-1 space-y-2 p-4">
        {menuItems.map((item) => (
          <div key={item.id}>
            <div
              className={`flex items-center gap-3 px-4 py-3 rounded-lg cursor-pointer transition-all ${
                tab === item.title
                  ? "bg-blue-600 text-white shadow-lg"
                  : "hover:bg-gray-700 text-gray-300"
              }`}
              onClick={() => {
                if (item.title === "Logout") {
                  handleLogout();
                } else {
                  setTab(item.title);
                }
                if (onClose) onClose();
              }}
              title={collapsed ? item.title : ""}
            >
              <div className="flex-shrink-0">
                {React.cloneElement(item.icon, { size: 20 })}
              </div>
              {!collapsed && (
                <span className="font-medium">{item.title}</span>
              )}
            </div>
          </div>
        ))}
      </nav>

      {/* Footer */}
      {!collapsed && (
        <div className="p-4 border-t border-gray-700 text-xs text-gray-400">
          <div>Website Monitor</div>
          <div className="text-gray-500 mt-1">v1.0.0</div>
        </div>
      )}
    </aside>
  );
}
