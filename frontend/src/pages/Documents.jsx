
import { useEffect, useState } from "react";

import {
    getDocuments,
    uploadDocument,
    deleteDocument
} from "../services/api";

import "../styles/dashboard.css";

function Documents() {

    const [files, setFiles] = useState([]);
    const [loading, setLoading] = useState(false);
    const [deletingId, setDeletingId] = useState(null);
    const [error, setError] = useState("");

    // Load documents from backend
    useEffect(() => {
        getDocuments()
            .then(data => setFiles(data))
            .catch(() => {
                setError("Could not connect to backend.");
            });
    }, []);

    // Upload selected PDFs
    const handleUpload = async (event) => {

        const selectedFiles = Array.from(
            event.target.files || []
        );

        setError("");

        for (const file of selectedFiles) {

            try {
                setLoading(true);

                const uploadedFile = await uploadDocument(file);

                setFiles(previous => [
                    ...previous,
                    uploadedFile
                ]);

            } catch (err) {

                setError(
                    err.response?.data?.detail ||
                    "Upload failed. Please try again."
                );

            } finally {
                setLoading(false);
            }
        }

        event.target.value = "";
    };

    // Delete selected document
    const handleDelete = async (documentId, filename) => {

        const confirmed = window.confirm(
            `Are you sure you want to delete "${filename}"?`
        );

        if (!confirmed) return;

        try {
            setError("");
            setDeletingId(documentId);

            await deleteDocument(documentId);

            setFiles(previous =>
                previous.filter(
                    file => (file.document_id || file.id) !== documentId
                )
            );

        } catch (err) {

            setError(
                err.response?.data?.detail ||
                "Could not delete document. Please try again."
            );

        } finally {
            setDeletingId(null);
        }
    };

    return (
        <div className="page-container">

            <div className="page-header">
                <div>
                    <h1>Documents</h1>
                    <p>Manage your knowledge base documents.</p>
                </div>

                <label className="primary-btn">
                    {loading ? "Uploading..." : "+ Upload PDF"}

                    <input
                        type="file"
                        accept=".pdf,application/pdf"
                        multiple
                        onChange={handleUpload}
                        disabled={loading}
                        hidden
                    />
                </label>
            </div>

            {error && (
                <p style={{ color: "red" }}>{error}</p>
            )}

            <div className="document-list">

                {files.length === 0 ? (
                    <p>No documents uploaded yet.</p>
                ) : (
                    files.map(file => {

                        const documentId =
                            file.document_id || file.id;

                        return (
                            <div
                                className="document-card"
                                key={documentId}
                            >
                                <div className="document-info">
    <h3>{file.filename}</h3>
    <p>
        PDF Document
        {file.chunks !== undefined &&
            ` • ${file.chunks} chunks`}

        {file.uploaded_at && (
            ` • Uploaded: ${new Date(
                file.uploaded_at
            ).toLocaleDateString("en-IN")}`
        )}
    </p>
</div>

                                <div className="document-actions">
                                    <span className="status-ready">
                                        {file.status || "Ready"}
                                    </span>

                                    <button
                                        type="button"
                                        onClick={() =>
                                            handleDelete(
                                                documentId,
                                                file.filename
                                            )
                                        }
                                        disabled={deletingId === documentId}
                                        style={{
                                            background: "#dc2626",
                                            color: "white",
                                            border: "none",
                                            borderRadius: "6px",
                                            padding: "8px 12px",
                                            cursor: "pointer"
                                        }}
                                    >
                                        {deletingId === documentId
                                            ? "Deleting..."
                                            : "Delete"}
                                    </button>
                                </div>
                            </div>
                        );
                    })
                )}

            </div>

        </div>
    );
}

export default Documents;
