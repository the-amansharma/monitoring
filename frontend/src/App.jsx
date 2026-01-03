import React, { useEffect, useState, useRef } from "react";
import api from "./utils/api";
import Cookies from "js-cookie";
import Sidebar from "./components/Sidebar";
import Topbar from "./components/Topbar";
import SiteCard from "./components/SiteCard";
import AddEditSiteModal from "./components/AddEditSiteModal";
import DeleteConfirmationModal from "./components/DeleteConfirmationModal";
import { ToastContainer, toast } from "react-toastify";
import "react-toastify/dist/ReactToastify.css";
import { FaServer, FaExclamationTriangle, FaTachometerAlt, FaClock, FaArrowUp, FaArrowDown, FaNetworkWired } from "react-icons/fa";

const API = import.meta.env.VITE_API_URL || "http://localhost:5000/api";

export default function App() {
  const [sites, setSites] = useState([]);
  const [loading, setLoading] = useState(true);
  const [intervalTime, setIntervalTime] = useState(
    Number(localStorage.getItem("autoMonitorInterval")) || 60
  );
  const [soundOn, setSoundOn] = useState(
    JSON.parse(localStorage.getItem("soundOn")) ?? false
  );
  const [lastRefresh, setLastRefresh] = useState(null);

  const audioRef = useRef(null);
  const [collapsed, setCollapsed] = useState(false); 
  const [tab, setTab] = useState("Dashboard");
  const [modalOpen, setModalOpen] = useState(false);
  const [editingSite, setEditingSite] = useState(null);
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [siteToDelete, setSiteToDelete] = useState(null);
  const [isDeleting, setIsDeleting] = useState(false); 

  // ---------------- Load Settings ----------------
  const loadSettings = async () => {
    try {
      const res = await api.get("/settings");
      const globalInterval = res.data.global_monitor_interval;
      if (globalInterval) {
        const interval = Number(globalInterval);
        if (!isNaN(interval) && interval > 0) {
          setIntervalTime(interval);
          localStorage.setItem("autoMonitorInterval", interval);
        }
      }
    } catch (err) {
      console.error("Error loading settings", err);
      // Use default from localStorage if settings load fails
    }
  };

  // ---------------- Load Sites ----------------
  const loadSites = async () => {
    setLoading(true);
    try {
      // Request websites without history (no longer needed)
      const res = await api.get("/websites?include_history=false");
      const mergedSites = res.data.map((s) => ({
        ...s,
        notifications_enabled: Cookies.get(`notify_${s.id}`) === "true" || false,
      }));
      setSites(mergedSites);
      setLastRefresh(new Date().toISOString());
    } catch (err) {
      console.error("Error loading sites", err);
      const errorMsg = err.response?.data?.error || err.message || "Failed to load sites";
      toast.error(errorMsg);
      if (err.response?.status === 401) {
        // Token expired, will be handled by interceptor
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSettings();
    loadSites();
  }, []);

  // ---------------- SSE Connection ----------------
  useEffect(() => {
    const token = localStorage.getItem('access_token');
    if (!token) {
      return; // Don't connect if not logged in
    }
    
    // EventSource doesn't support custom headers, so pass token as query parameter
    const eventSource = new EventSource(`${API}/updates?token=${encodeURIComponent(token)}`);

    eventSource.onmessage = (e) => {
      const updatedSite = JSON.parse(e.data);
      setSites((prev) =>
        prev.map((s) => {
          if (s.id === updatedSite.id) {
            // Use the history from the updated site (backend sends last 10)
            // Backend already sends history in chronological order (oldest to newest)
            return {
              ...updatedSite,
              notifications_enabled: s.notifications_enabled || false,
            };
          }
          return s;
        })
      );
      // Update last refresh on SSE update
      setLastRefresh(new Date().toISOString());
    };

    eventSource.onerror = (err) => {
      console.error("SSE error:", err);
      eventSource.close();
    };

    return () => eventSource.close();
  }, []);

  // ---------------- Manual Check ----------------
  const manualCheckLocks = useRef({});

  const onManualCheck = async (id) => {
    if (manualCheckLocks.current[id]) return;
    manualCheckLocks.current[id] = true;

    try {
      const res = await api.post(`/websites/${id}/check`);
      const updatedSite = res.data;
      setSites((prev) =>
        prev.map((site) => (site.id === id ? updatedSite : site))
      );
      toast.success(`Manual check completed for ${updatedSite.name}`);
    } catch (err) {
      const errorMsg = err.response?.data?.error || err.message || "Manual check failed";
      toast.error(errorMsg);
    } finally {
      manualCheckLocks.current[id] = false;
    }
  };

  // ---------------- Sound Alert ----------------
  useEffect(() => {
    if (!audioRef.current) return;
    audioRef.current.volume = 0.3;
  }, []);

  useEffect(() => {
    const downSites = sites.filter((s) => s.status === "down");
    const currentDownCount = downSites.length;
    const hasDownSites = currentDownCount > 0;
    
    if (!audioRef.current) return;

    // Stop audio if sound is turned off OR no sites are down
    if (!soundOn || !hasDownSites) {
      if (audioRef.current.paused === false) {
        audioRef.current.pause();
        audioRef.current.currentTime = 0;
      }
      return;
    }

    // Play sound immediately if sound is ON and there are down sites
    if (soundOn && hasDownSites) {
      // Only play if not already playing to avoid restarting
      if (audioRef.current.paused) {
        audioRef.current.play().catch((err) => {
          console.error("Error playing sound:", err);
        });
      }
    }
  }, [sites, soundOn]);

  const handleDeleteClick = (site) => {
    setSiteToDelete(site);
    setDeleteModalOpen(true);
  };

  const onDelete = async () => {
    if (!siteToDelete) return;
    
    setIsDeleting(true);
    try {
      await api.delete(`/websites/${siteToDelete.id}`);
      Cookies.remove(`notify_${siteToDelete.id}`);
      setSites((prev) => prev.filter((s) => s.id !== siteToDelete.id));
      toast.success("Site deleted successfully");
      setDeleteModalOpen(false);
      setSiteToDelete(null);
    } catch (err) {
      const errorMsg = err.response?.data?.error || err.message || "Failed to delete site";
      toast.error(errorMsg);
    } finally {
      setIsDeleting(false);
    }
  };

  const handleDeleteCancel = () => {
    setDeleteModalOpen(false);
    setSiteToDelete(null);
  };

  // ---------------- Toggle Notifications ----------------
  const onToggleNotifications = (site) => {
    const newValue = !site.notifications_enabled;
    Cookies.set(`notify_${site.id}`, newValue, { expires: 30 });
    setSites((prev) =>
      prev.map((s) =>
        s.id === site.id ? { ...s, notifications_enabled: newValue } : s
      )
    );
    toast.success(`Notifications ${newValue ? "enabled" : "disabled"}`);
  };

  const intervalLabels = {
    30: "30s",
    60: "1 minute",
    120: "2 minutes",
    300: "5 minutes",
    600: "10 minutes",
    900: "15 minutes",
    1800: "30 minutes"
  };

  const setGlobalInterval = async (val) => {
    try {
      const res = await api.post(`/settings/global-interval`, { interval: val });
      const appliedInterval = res.data.interval;
      setIntervalTime(appliedInterval);
      localStorage.setItem("autoMonitorInterval", appliedInterval);
      const label = intervalLabels[appliedInterval] || `${appliedInterval}s`;
      toast.success(`Auto Monitor interval set to ${label}`);
    } catch (err) {
      const errorMsg = err.response?.data?.error || err.message || "Failed to set Auto Monitor interval";
      toast.error(errorMsg);
    }
  };

  // Calculate statistics
  const stats = {
    total: sites.length,
    up: sites.filter((s) => s.status === "up").length,
    down: sites.filter((s) => s.status === "down").length,
    highLatency: sites.filter((s) => s.status === "high_latency").length,
    avgResponseTime: sites.length === 0 ? 0 : (
      sites.reduce((total, s) => {
        return total + (s.latest_response_time || 0);
      }, 0) / sites.length
    ),
    uptime: sites.length === 0 ? 0 : (
      sites.reduce((total, s) => total + (s.uptime || 0), 0) / sites.length
    ),
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
      <ToastContainer 
        position="top-right" 
        autoClose={3000}
        hideProgressBar={false}
        newestOnTop
        closeOnClick
        rtl={false}
        pauseOnFocusLoss
        draggable
        pauseOnHover
        theme="light"
      />

      <Sidebar 
        collapsed={collapsed} 
        setCollapsed={setCollapsed} 
        tab={tab} 
        setTab={setTab} 
      />

      <div className={`transition-all duration-300 ${
        collapsed ? 'ml-16 md:ml-20' : 'ml-64'
      }`}>
        <div className="p-4 md:p-6">

          <Topbar 
            onAddClick={() => {
              setEditingSite(null);
              setModalOpen(true);
            }}
            onRefresh={loadSites}
            lastRefresh={lastRefresh}
          >
            <div className="flex flex-wrap items-center gap-2 md:gap-3">
              <div className="flex items-center gap-2 bg-white/20 px-2 md:px-3 py-1 md:py-1.5 rounded-lg backdrop-blur-sm">
                <span className="text-xs md:text-sm font-medium hidden sm:inline">Auto Monitoring:</span>
                <span className="text-xs md:text-sm font-medium sm:hidden">Auto:</span>
                <select
                  value={intervalTime}
                  onChange={(e) => setGlobalInterval(Number(e.target.value))}
                  className="bg-white/90 text-gray-900 border-0 rounded px-1 md:px-2 py-1 text-xs md:text-sm font-medium focus:outline-none focus:ring-2 focus:ring-white/50"
                >
                  <option value={30}>30s</option>
                  <option value={60}>1m</option>
                  <option value={120}>2m</option>
                  <option value={300}>5m</option>
                  <option value={600}>10m</option>
                  <option value={900}>15m</option>
                  <option value={1800}>30m</option>
                </select>
              </div>
              <div className="flex items-center gap-2 bg-white/20 px-2 md:px-3 py-1 md:py-1.5 rounded-lg backdrop-blur-sm">
                <span className="text-xs md:text-sm font-medium">Sound:</span>
                <button
                  onClick={() => setSoundOn(!soundOn)}
                  className={`px-2 md:px-3 py-1 rounded text-xs md:text-sm font-medium transition-colors ${
                    soundOn 
                      ? "bg-green-500 text-white hover:bg-green-600" 
                      : "bg-white/50 text-gray-700 hover:bg-white/70"
                  }`}
                >
                  {soundOn ? "ON" : "OFF"}
                </button>
              </div>
            </div>
          </Topbar>

          <audio ref={audioRef} loop>
            <source src="/alertNew.wav" type="audio/mpeg" />
          </audio>

          {/* Statistics Cards */}
          <div className="mt-6 md:mt-8 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 md:gap-6">
            {/* Total Sites */}
            <div className="group relative bg-white rounded-xl md:rounded-2xl shadow-lg hover:shadow-xl transition-all duration-300 overflow-hidden border border-gray-100">
              <div className="absolute inset-0 bg-gradient-to-br from-blue-500/10 to-indigo-500/10 opacity-0 group-hover:opacity-100 transition-opacity duration-300"></div>
              <div className="relative p-4 md:p-6">
                <div className="flex items-center justify-between mb-3 md:mb-4">
                  <div className="p-2 md:p-3 bg-gradient-to-br from-blue-500 to-blue-600 rounded-xl shadow-lg">
                    <FaServer className="text-white text-lg md:text-xl" />
                  </div>
                  <div className={`px-2 md:px-3 py-1 rounded-full text-xs font-semibold ${
                    stats.total > 0 ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-600'
                  }`}>
                    {stats.total > 0 ? <FaArrowUp className="inline mr-1 text-xs" /> : null}
                    <span>Active</span>
                  </div>
                </div>
                <div className="text-xs md:text-sm font-medium text-gray-600 mb-1">Total Sites</div>
                <div className="text-3xl md:text-4xl font-bold text-gray-900">{stats.total}</div>
                <div className="mt-2 text-xs text-gray-500">
                  {stats.up} operational, {stats.down} down
                </div>
              </div>
            </div>

            {/* Sites Down */}
            <div className="group relative bg-white rounded-xl md:rounded-2xl shadow-lg hover:shadow-xl transition-all duration-300 overflow-hidden border border-gray-100">
              <div className="absolute inset-0 bg-gradient-to-br from-red-500/10 to-rose-500/10 opacity-0 group-hover:opacity-100 transition-opacity duration-300"></div>
              <div className="relative p-4 md:p-6">
                <div className="flex items-center justify-between mb-3 md:mb-4">
                  <div className="p-2 md:p-3 bg-gradient-to-br from-red-500 to-red-600 rounded-xl shadow-lg">
                    <FaExclamationTriangle className="text-white text-lg md:text-xl" />
                  </div>
                  <div className={`px-2 md:px-3 py-1 rounded-full text-xs font-semibold ${
                    stats.down > 0 ? 'bg-red-100 text-red-700 animate-pulse' : 'bg-green-100 text-green-700'
                  }`}>
                    <span>{stats.down > 0 ? 'Critical' : 'All Good'}</span>
                  </div>
                </div>
                <div className="text-xs md:text-sm font-medium text-gray-600 mb-1">Sites Down</div>
                <div className={`text-3xl md:text-4xl font-bold ${stats.down > 0 ? 'text-red-600' : 'text-gray-900'}`}>
                  {stats.down}
                </div>
                <div className="mt-2 text-xs text-gray-500 line-clamp-2">
                  {stats.down > 0 ? 'Immediate attention required' : 'All systems operational'}
                </div>
              </div>
            </div>

            {/* Average Response Time */}
            <div className="group relative bg-white rounded-xl md:rounded-2xl shadow-lg hover:shadow-xl transition-all duration-300 overflow-hidden border border-gray-100">
              <div className="absolute inset-0 bg-gradient-to-br from-yellow-500/10 to-amber-500/10 opacity-0 group-hover:opacity-100 transition-opacity duration-300"></div>
              <div className="relative p-4 md:p-6">
                <div className="flex items-center justify-between mb-3 md:mb-4">
                  <div className="p-2 md:p-3 bg-gradient-to-br from-yellow-500 to-amber-500 rounded-xl shadow-lg">
                    <FaTachometerAlt className="text-white text-lg md:text-xl" />
                  </div>
                  <div className={`px-2 md:px-3 py-1 rounded-full text-xs font-semibold ${
                    stats.avgResponseTime > 2000 ? 'bg-red-100 text-red-700' : 
                    stats.avgResponseTime > 1000 ? 'bg-yellow-100 text-yellow-700' : 
                    'bg-green-100 text-green-700'
                  }`}>
                    <span>
                      {stats.avgResponseTime > 2000 ? 'Slow' : stats.avgResponseTime > 1000 ? 'Moderate' : 'Fast'}
                    </span>
                  </div>
                </div>
                <div className="text-xs md:text-sm font-medium text-gray-600 mb-1">Avg Response Time</div>
                <div className="text-3xl md:text-4xl font-bold text-gray-900">
                  {stats.avgResponseTime > 0 ? `${(stats.avgResponseTime / 1000).toFixed(2)}s` : '—'}
                </div>
                <div className="mt-2 text-xs text-gray-500">
                  Across all monitored sites
                </div>
              </div>
            </div>

            {/* Average Uptime */}
            <div className="group relative bg-white rounded-xl md:rounded-2xl shadow-lg hover:shadow-xl transition-all duration-300 overflow-hidden border border-gray-100">
              <div className="absolute inset-0 bg-gradient-to-br from-green-500/10 to-emerald-500/10 opacity-0 group-hover:opacity-100 transition-opacity duration-300"></div>
              <div className="relative p-4 md:p-6">
                <div className="flex items-center justify-between mb-3 md:mb-4">
                  <div className="p-2 md:p-3 bg-gradient-to-br from-green-500 to-emerald-600 rounded-xl shadow-lg">
                    <FaClock className="text-white text-lg md:text-xl" />
                  </div>
                  <div className={`px-2 md:px-3 py-1 rounded-full text-xs font-semibold ${
                    stats.uptime >= 99 ? 'bg-green-100 text-green-700' : 
                    stats.uptime >= 95 ? 'bg-yellow-100 text-yellow-700' : 
                    'bg-red-100 text-red-700'
                  }`}>
                    <span>
                      {stats.uptime >= 99 ? 'Excellent' : stats.uptime >= 95 ? 'Good' : 'Poor'}
                    </span>
                  </div>
                </div>
                <div className="text-xs md:text-sm font-medium text-gray-600 mb-1">Average Uptime</div>
                <div className="text-3xl md:text-4xl font-bold text-gray-900">
                  {stats.uptime > 0 ? `${stats.uptime.toFixed(1)}%` : '—'}
                </div>
                <div className="mt-2 text-xs text-gray-500">
                  System reliability metric
                </div>
              </div>
            </div>
          </div>

          {/* Sites Down Alerts */}
          {sites.some((s) => s.status === "down") && (
            <div className="mt-6 md:mt-8 bg-gradient-to-r from-red-50 to-rose-50 p-4 md:p-6 rounded-xl md:rounded-2xl shadow-lg border-l-4 border-red-500 animate-fade-in">
              <div className="flex flex-col sm:flex-row sm:items-center gap-3 mb-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-red-500 rounded-lg flex-shrink-0">
                    <FaExclamationTriangle className="text-white text-base" />
                  </div>
                  <h2 className="text-lg md:text-xl font-bold text-red-700">
                    Critical: Sites Down
                  </h2>
                </div>
                <span className="px-3 py-1 bg-red-500 text-white rounded-full text-xs font-semibold w-fit">
                  {sites.filter((s) => s.status === "down").length} Issue{sites.filter((s) => s.status === "down").length !== 1 ? 's' : ''}
                </span>
              </div>
              <div className="overflow-x-auto -mx-4 md:mx-0">
                <div className="inline-block min-w-full align-middle px-4 md:px-0">
                  <table className="min-w-full text-xs md:text-sm">
                    <thead>
                      <tr className="text-gray-700 border-b-2 border-red-200">
                        <th className="text-left py-3 md:py-4 px-2 md:px-4 font-bold">Site</th>
                        <th className="text-left py-3 md:py-4 px-2 md:px-4 font-bold hidden sm:table-cell">URL</th>
                        <th className="text-left py-3 md:py-4 px-2 md:px-4 font-bold">Response</th>
                        <th className="text-left py-3 md:py-4 px-2 md:px-4 font-bold">Error</th>
                      </tr>
                    </thead>
                  <tbody>
                    {sites
                      .filter((s) => s.status === "down")
                      .map((s) => {
                        return (
                          <tr key={s.id} className="border-b border-red-100 hover:bg-red-100/50 transition-colors">
                            <td className="py-3 md:py-4 px-2 md:px-4 font-semibold text-gray-900">
                              <div className="flex flex-col">
                                <span className="truncate max-w-[150px] md:max-w-none">{s.name}</span>
                                <span className="text-gray-600 text-xs font-mono truncate sm:hidden mt-1">{s.url}</span>
                              </div>
                            </td>
                            <td className="py-3 md:py-4 px-2 md:px-4 text-gray-700 truncate max-w-xs font-mono text-xs hidden sm:table-cell">{s.url}</td>
                            <td className="py-3 md:py-4 px-2 md:px-4">
                              {s.latest_response_time 
                                ? <span className="px-2 py-1 bg-red-100 text-red-700 rounded text-xs font-medium whitespace-nowrap">
                                    {s.latest_response_time} ms
                                  </span>
                                : "—"}
                            </td>
                            <td className="py-3 md:py-4 px-2 md:px-4">
                              <span className="px-2 py-1 bg-red-200 text-red-800 rounded text-xs font-medium break-words max-w-[200px] md:max-w-none">
                                {s.latest_http_code && s.latest_http_code !== 0
                                  ? `HTTP ${s.latest_http_code}${s.latest_error ? ` - ${s.latest_error}` : ''}`
                                  : s.latest_error || "Connection Failed"}
                              </span>
                            </td>
                          </tr>
                        );
                      })}
                  </tbody>
                </table>
                </div>
              </div>
            </div>
          )}

          {/* Sites Grid */}
          <div className="mt-6 md:mt-8">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4 md:mb-6">
              <h2 className="text-xl md:text-2xl font-bold text-gray-900">Monitored Websites</h2>
              {loading && (
                <div className="flex items-center gap-2 text-gray-600">
                  <div className="w-4 h-4 border-2 border-blue-500 border-t-transparent rounded-full animate-spin"></div>
                  <span className="text-sm">Loading...</span>
                </div>
              )}
            </div>
            
            {!loading && sites.length === 0 && (
              <div className="text-center py-12 md:py-16 bg-white rounded-xl md:rounded-2xl shadow-lg border-2 border-dashed border-gray-300 px-4">
                <div className="p-4 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-2xl w-20 h-20 md:w-24 md:h-24 mx-auto mb-4 flex items-center justify-center">
                  <FaNetworkWired className="text-white text-4xl md:text-5xl" />
                </div>
                <h3 className="text-lg md:text-xl font-semibold text-gray-700 mb-2">No websites monitored</h3>
                <p className="text-sm md:text-base text-gray-500 mb-6">Get started by adding your first website to monitor</p>
              </div>
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 md:gap-6">
              {!loading && sites
                .slice()
                .sort((a, b) => {
                  const order = { down: 0, high_latency: 1, unknown: 2, up: 3 };
                  const priorityA = order[a.status] ?? 4;
                  const priorityB = order[b.status] ?? 4;
                  if (priorityA !== priorityB) return priorityA - priorityB;
                  const responseA = a.latest_response_time || 0;
                  const responseB = b.latest_response_time || 0;
                  return responseB - responseA;
                })
                .map((site) => (
                  <SiteCard 
                    key={site.id}
                    site={site}
                    lastResponse={null}
                    onEdit={() => {
                      setEditingSite(site);
                      setModalOpen(true);
                    }}
                    onDelete={() => handleDeleteClick(site)}
                    onManualCheck={() => onManualCheck(site.id)}
                    onToggleNotifications={() => onToggleNotifications(site)}
                  />
                ))}
            </div>
          </div>
        </div>
      </div>

      {modalOpen && (
        <AddEditSiteModal
          site={editingSite}
          onClose={() => setModalOpen(false)}
          onSaved={() => {
            setModalOpen(false);
            loadSites();
          }}
        />
      )}

      {deleteModalOpen && (
        <DeleteConfirmationModal
          site={siteToDelete}
          onConfirm={onDelete}
          onCancel={handleDeleteCancel}
          isDeleting={isDeleting}
        />
      )}
    </div>
  );
}
