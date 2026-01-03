import React from "react";
import { FaExclamationTriangle, FaTrash } from "react-icons/fa";

export default function DeleteConfirmationModal({ site, onConfirm, onCancel, isDeleting }) {
  if (!site) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg p-6 w-full max-w-md shadow-xl animate-fade-in">
        <div className="flex items-center gap-4 mb-4">
          <div className="p-3 bg-red-100 rounded-full">
            <FaExclamationTriangle className="text-red-600 text-2xl" />
          </div>
          <div className="flex-1">
            <h2 className="text-xl font-bold text-gray-900">Delete Website</h2>
            <p className="text-sm text-gray-600 mt-1">This action cannot be undone</p>
          </div>
        </div>

        <div className="mb-6">
          <p className="text-gray-700 mb-2">
            Are you sure you want to delete the following website?
          </p>
          <div className="bg-gray-50 p-3 rounded-lg border border-gray-200">
            <div className="font-semibold text-gray-900">{site.name}</div>
            <div className="text-sm text-gray-600 font-mono truncate">{site.url}</div>
          </div>
        </div>

        <div className="flex flex-col sm:flex-row justify-end gap-3">
          <button
            type="button"
            onClick={onCancel}
            disabled={isDeleting}
            className="px-4 py-2 rounded-lg border border-gray-300 hover:bg-gray-50 transition-colors font-medium text-gray-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={isDeleting}
            className="px-4 py-2 rounded-lg bg-red-600 text-white hover:bg-red-700 transition-colors font-medium flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isDeleting ? (
              <>
                <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></span>
                Deleting...
              </>
            ) : (
              <>
                <FaTrash />
                Delete Website
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

