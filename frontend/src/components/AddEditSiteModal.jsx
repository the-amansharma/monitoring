import React, { useState, useEffect, useRef } from "react";
import api from "../utils/api";
import { toast } from "react-toastify";

export default function AddEditSiteModal({ site, onClose, onSaved }) {
  const [name, setName] = useState("");
  const [url, setUrl] = useState("");
  const [sslExpiryDate, setSslExpiryDate] = useState("");
  const [autoDetectSsl, setAutoDetectSsl] = useState(true);
  const [saving, setSaving] = useState(false);
  const nameRef = useRef(null);

  useEffect(() => {
    if (site) {
      setName(site.name);
      setUrl(site.url);
      if (site.ssl_expiry_date) {
        // Format date for input (YYYY-MM-DD)
        const date = new Date(site.ssl_expiry_date);
        setSslExpiryDate(date.toISOString().split('T')[0]);
      } else {
        setSslExpiryDate("");
      }
      setAutoDetectSsl(false); // Don't auto-detect when editing
    } else {
      setName("");
      setUrl("");
      setSslExpiryDate("");
      setAutoDetectSsl(true);
    }

    // Auto-focus the name field
    setTimeout(() => nameRef.current?.focus(), 100);
  }, [site]);

  const isValidUrl = (str) => {
    try {
      return Boolean(new URL(str));
    } catch {
      return false;
    }
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!name.trim() || !url.trim()) {
      toast.error("Please fill in all fields.");
      return;
    }
    if (!isValidUrl(url)) {
      toast.error("Please enter a valid URL (https://...)");
      return;
    }

    try {
      setSaving(true);

      const payload = {
        name,
        url,
        auto_detect_ssl: autoDetectSsl && url.startsWith('https://'),
      };

      // Add SSL expiry date if provided
      if (sslExpiryDate) {
        payload.ssl_expiry_date = sslExpiryDate;
      }

      if (site) {
        // Edit existing site
        await api.put(`/websites/${site.id}`, payload);
      } else {
        // Add new site
        await api.post(`/websites`, payload);
      }

      toast.success(`Site ${site ? "updated" : "added"} successfully!`);
      onSaved();
      onClose();
    } catch (err) {
      console.error("Save site error:", err);
      console.error("Response:", err.response);
      const errorMsg = err.response?.data?.error || err.response?.data?.message || err.message || "Unknown error";
      toast.error(`Error saving site: ${errorMsg}`);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4 overflow-y-auto">
      <div className="bg-white rounded-lg p-4 md:p-6 w-full max-w-md shadow-lg animate-fade-in relative my-4 max-h-[calc(100vh-2rem)] overflow-y-auto">
        {saving && (
          <div className="absolute inset-0 bg-white bg-opacity-70 flex items-center justify-center rounded-lg z-10">
            <span className="w-10 h-10 border-4 border-blue-600 border-t-transparent rounded-full animate-spin"></span>
          </div>
        )}

        <h2 className="text-lg md:text-xl font-semibold mb-4">{site ? "Edit Site" : "Add Site"}</h2>
        <form onSubmit={onSubmit} className="flex flex-col gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Site Name *
            </label>
            <input
              ref={nameRef}
              type="text"
              placeholder="e.g., My Website"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full border px-3 py-2 rounded focus:outline-none focus:ring-2 focus:ring-blue-400"
              required
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Site URL *
            </label>
            <input
              type="url"
              placeholder="https://example.com"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              className="w-full border px-3 py-2 rounded focus:outline-none focus:ring-2 focus:ring-blue-400"
              required
            />
          </div>

          {url.startsWith('https://') && (
            <div className="space-y-3 p-3 bg-blue-50 rounded-lg">
              <div className="flex items-center gap-2">
                <input
                  type="checkbox"
                  id="autoDetectSsl"
                  checked={autoDetectSsl}
                  onChange={(e) => setAutoDetectSsl(e.target.checked)}
                  className="w-4 h-4"
                />
                <label htmlFor="autoDetectSsl" className="text-sm font-medium text-gray-700">
                  Auto-detect SSL expiry date
                </label>
              </div>

              {!autoDetectSsl && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    SSL Expiry Date (Optional)
                  </label>
                  <input
                    type="date"
                    value={sslExpiryDate}
                    onChange={(e) => setSslExpiryDate(e.target.value)}
                    className="w-full border px-3 py-2 rounded focus:outline-none focus:ring-2 focus:ring-blue-400"
                    min={new Date().toISOString().split('T')[0]}
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    Manually set the SSL certificate expiry date
                  </p>
                </div>
              )}
            </div>
          )}

          <div className="flex flex-col sm:flex-row justify-end gap-2 mt-4 pt-4 border-t">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded border hover:bg-gray-100 transition-colors order-2 sm:order-1"
              disabled={saving}
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded bg-blue-600 text-white hover:bg-blue-700 flex items-center justify-center gap-2 transition-colors disabled:opacity-50 order-1 sm:order-2"
              disabled={saving}
            >
              {saving && (
                <span className="w-5 h-5 border-4 border-white border-t-transparent rounded-full animate-spin"></span>
              )}
              Save
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
