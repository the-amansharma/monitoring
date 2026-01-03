import React, { useState, useEffect, useMemo } from "react";
import { FaEdit, FaTrash, FaCheckCircle, FaExclamationTriangle, FaClock, FaChartLine, FaBell } from "react-icons/fa";

export default function SiteCard({
  site,
  onEdit,
  onDelete,
  onManualCheck,
  lastResponse,
}) {
  const [currentTime, setCurrentTime] = useState(new Date());

  // Update current time every second for dynamic timer
  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentTime(new Date());
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  // Get last response data from site object (latest_response_time, latest_error, latest_http_code)
  const last = {
    ms: site.latest_response_time || 0,
    response_time_ms: site.latest_response_time || 0,
    error: site.latest_error || 'OK',
    code: site.latest_http_code || 0
  };

  // Format last checked time dynamically
  const formatLastChecked = (timestamp) => {
    if (!timestamp) return "Never checked";
    try {
      // Handle ISO string format
      let date;
      if (typeof timestamp === 'string') {
        if (timestamp.includes('T')) {
          // ISO format - ensure UTC if no timezone specified
          // If it doesn't end with Z or timezone offset, treat as UTC
          if (!timestamp.includes('Z') && !timestamp.match(/[+-]\d{2}:\d{2}$/)) {
            // Append 'Z' to indicate UTC
            date = new Date(timestamp + 'Z');
          } else {
            date = new Date(timestamp);
          }
        } else if (timestamp.includes(' ')) {
          // Handle space-separated format (YYYY-MM-DD HH:MM:SS) - treat as UTC
          const [datePart, timePart] = timestamp.split(' ');
          const [year, month, day] = datePart.split('-').map(Number);
          const [hours, minutes, seconds = 0] = timePart.split(':').map(Number);
          date = new Date(Date.UTC(year, month - 1, day, hours, minutes, seconds));
        } else {
          date = new Date(timestamp);
        }
      } else {
        date = new Date(timestamp);
      }
      
      if (isNaN(date.getTime())) {
        return "Unknown";
      }
      
      const now = currentTime;
      const diffMs = now - date;
      const diffSecs = Math.floor(diffMs / 1000);
      
      if (diffSecs < 10) return "Just now";
      if (diffSecs < 60) return `${diffSecs}s ago`;
      const diffMins = Math.floor(diffSecs / 60);
      if (diffMins < 60) return `${diffMins}m ago`;
      const diffHours = Math.floor(diffMins / 60);
      if (diffHours < 24) return `${diffHours}h ago`;
      const diffDays = Math.floor(diffHours / 24);
      if (diffDays < 7) return `${diffDays}d ago`;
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

  // Status configurations with modern gradients
  const statusConfig = {
    up: {
      bg: "bg-gradient-to-br from-green-50 to-emerald-50",
      border: "border-green-200",
      badge: "bg-gradient-to-r from-green-500 to-emerald-600 text-white",
      icon: <FaCheckCircle className="text-green-600" />,
      pulse: false,
    },
    high_latency: {
      bg: "bg-gradient-to-br from-yellow-50 to-amber-50",
      border: "border-yellow-200",
      badge: "bg-gradient-to-r from-yellow-500 to-amber-600 text-white",
      icon: <FaClock className="text-yellow-600" />,
      pulse: false,
    },
    down: {
      bg: "bg-gradient-to-br from-red-50 to-rose-50",
      border: "border-red-200",
      badge: "bg-gradient-to-r from-red-500 to-rose-600 text-white",
      icon: <FaExclamationTriangle className="text-red-600" />,
      pulse: true,
    },
    unknown: {
      bg: "bg-gradient-to-br from-gray-50 to-slate-50",
      border: "border-gray-200",
      badge: "bg-gradient-to-r from-gray-500 to-slate-600 text-white",
      icon: <FaClock className="text-gray-600" />,
      pulse: false,
    },
  };

  const config = statusConfig[site.status] || statusConfig.unknown;

  // SSL status colors
  const getSslStatusColor = (sslStatus, daysUntilExpiry) => {
    if (!sslStatus || sslStatus === 'unknown') return 'text-gray-600';
    if (sslStatus === 'expired') return 'text-red-600';
    if (sslStatus === 'critical') return 'text-red-600';
    if (sslStatus === 'expiring_soon') return 'text-yellow-600';
    return 'text-green-600';
  };

  const getSslStatusBadge = (sslStatus, daysUntilExpiry) => {
    if (!sslStatus || sslStatus === 'unknown') {
      return <span className="text-xs text-gray-600">SSL: Unknown</span>;
    }
    
    const colorClass = getSslStatusColor(sslStatus, daysUntilExpiry);
    const icons = {
      valid: '🔒',
      expiring_soon: '⚠️',
      critical: '🚨',
      expired: '❌',
    };
    
    const labels = {
      valid: 'Valid',
      expiring_soon: 'Expiring Soon',
      critical: 'Critical',
      expired: 'Expired',
    };
    
    return (
      <span className={`text-xs font-medium ${colorClass} flex items-center gap-1`}>
        <span>{icons[sslStatus] || '🔒'}</span>
        <span>SSL: {labels[sslStatus] || sslStatus}</span>
        {daysUntilExpiry !== null && daysUntilExpiry !== undefined && (
          <span className="text-xs opacity-75">
            ({daysUntilExpiry > 0 ? `${daysUntilExpiry} days` : 'Expired'})
          </span>
        )}
      </span>
    );
  };


  // Format error based on status
  const formatError = (resp) => {
    if (!resp) return "N/A";

    if (site.status === "down") {
      if (resp.error && resp.error.toLowerCase().includes("http")) {
        return resp.error;
      }
      return resp.code && resp.code !== 0
        ? `HTTP ${resp.code}`
        : resp.error || "Connection Failed";
    }

    if (site.status === "high_latency") {
      return "Slow response";
    }

    return "N/A";
  };

  const responseTime = last.ms || last.response_time_ms || 0;
  const responseTimeColor = responseTime > 2000 
    ? 'text-red-600' 
    : responseTime > 1000 
    ? 'text-yellow-600' 
    : 'text-green-600';

  // Memoize last checked display to update with currentTime
  const lastCheckedDisplay = useMemo(() => formatLastChecked(site.last_checked), [site.last_checked, currentTime]);

  return (
    <div
      className={`group relative ${config.bg} rounded-xl md:rounded-2xl shadow-lg hover:shadow-2xl transition-all duration-300 border-2 ${config.border} overflow-hidden ${
        config.pulse ? 'animate-pulse' : ''
      }`}
    >
      {/* Gradient overlay on hover */}
      <div className="absolute inset-0 bg-gradient-to-br from-white/50 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300 pointer-events-none"></div>
      
      <div className="relative p-4 md:p-6">
        {/* Header */}
        <div className="flex justify-between items-start mb-3 md:mb-4 gap-2">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1 md:mb-2">
              <span className="flex-shrink-0">{config.icon}</span>
              <h3 className="font-bold text-base md:text-lg text-gray-900 truncate">{site.name}</h3>
            </div>
            <p className="text-xs text-gray-600 truncate font-mono break-all">{site.url}</p>
          </div>
          <div className="flex gap-1 flex-shrink-0">
            {onEdit && (
              <button 
                onClick={onEdit}
                className="p-1.5 md:p-2 text-blue-600 hover:bg-blue-100 rounded-lg transition-all hover:scale-110"
                title="Edit"
              >
                <FaEdit className="text-xs md:text-sm" />
              </button>
            )}
            <button 
              onClick={onDelete}
              className="p-1.5 md:p-2 text-red-600 hover:bg-red-100 rounded-lg transition-all hover:scale-110"
              title="Delete"
            >
              <FaTrash className="text-xs md:text-sm" />
            </button>
          </div>
        </div>

        {/* Status Badge and Uptime */}
        <div className="flex flex-wrap items-center gap-2 md:gap-3 mb-3 md:mb-4">
          <span className={`px-2 md:px-3 py-1 md:py-1.5 rounded-lg text-xs font-bold shadow-md ${config.badge}`}>
            {site.status?.toUpperCase() || "UNKNOWN"}
          </span>
          {site.uptime !== undefined && (
            <div className="flex items-center gap-1 text-xs text-gray-700 bg-white/70 px-2 py-1 rounded-lg">
              <FaChartLine className="text-gray-500 text-xs" />
              <span className="font-semibold">{site.uptime.toFixed(1)}%</span>
              <span className="text-gray-500 hidden sm:inline">uptime</span>
            </div>
          )}
        </div>

        {/* Last Checked Timer */}
        <div className="mb-3 md:mb-4 p-2 md:p-3 bg-white/60 backdrop-blur-sm rounded-lg md:rounded-xl border border-gray-200">
          <div className="flex items-center gap-2 text-xs text-gray-700">
            <FaClock className="text-gray-500 flex-shrink-0" />
            <span className="font-medium">Last checked:</span>
            <span className="font-semibold text-gray-900">
              {lastCheckedDisplay}
            </span>
          </div>
        </div>

        {/* SSL Status */}
        {site.url?.startsWith('https://') && (
          <div className="mb-3 md:mb-4 p-2 md:p-3 bg-white/60 backdrop-blur-sm rounded-lg md:rounded-xl border border-gray-200">
            {getSslStatusBadge(site.ssl_status, site.ssl_days_until_expiry)}
          </div>
        )}

        {/* Response Time */}
        <div className="mb-3 md:mb-4 p-3 md:p-4 bg-white/70 backdrop-blur-sm rounded-lg md:rounded-xl border border-gray-200">
          <div className="flex items-center justify-between">
            <span className="text-xs md:text-sm font-medium text-gray-600">Response Time</span>
            <span className={`text-xl md:text-2xl font-bold ${responseTimeColor}`}>
              {responseTime > 0 ? `${responseTime} ms` : "N/A"}
            </span>
          </div>
        </div>

        {/* Error details */}
        {site.status !== "up" && (
          <div className="mb-3 md:mb-4 p-2 md:p-3 bg-red-100/80 backdrop-blur-sm rounded-lg md:rounded-xl border-2 border-red-200">
            <p className="text-xs font-semibold text-red-800 flex items-center gap-2 break-words">
              <FaExclamationTriangle className="flex-shrink-0" />
              <span className="break-words">{formatError(last)}</span>
            </p>
          </div>
        )}

        {/* Actions */}
        <div className="flex flex-col sm:flex-row justify-between items-stretch sm:items-center gap-2 sm:gap-0 pt-3 md:pt-4 border-t-2 border-gray-200">
          <button
            onClick={onManualCheck}
            className="px-3 md:px-4 py-2 md:py-2.5 bg-gradient-to-r from-blue-600 to-indigo-600 text-white text-xs md:text-sm font-semibold rounded-lg hover:from-blue-700 hover:to-indigo-700 transition-all shadow-md hover:shadow-lg transform hover:scale-105 flex items-center justify-center gap-2"
          >
            <FaCheckCircle />
            <span>Check Now</span>
          </button>
          {site.notificationsEnabled && (
            <div className="flex items-center justify-center gap-2 px-3 py-2 bg-yellow-100 text-yellow-700 rounded-lg">
              <FaBell className="text-xs md:text-sm" />
              <span className="text-xs font-semibold">Alerts ON</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
