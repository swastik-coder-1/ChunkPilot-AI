import { useEffect, useRef, useState } from "react";
import { X } from "lucide-react";
import API from "../services/api";
import "./PdfPreview.css";

function PdfPreview({ source, onClose }) {

    const dialogRef = useRef(null);

    const [pdfUrl, setPdfUrl] = useState(null);
    const [error, setError] = useState("");

    useEffect(() => {

        const dialog = dialogRef.current;

        dialog.showModal();

        return () => {
            if (dialog.open) {
                dialog.close();
            }
        };

    }, []);

    useEffect(() => {

        const controller = new AbortController();

        let objectUrl = null;
        let cancelled = false;

        async function loadPdf() {

            try {

                const response = await API.get(
                    `/documents/${source.document_id}/view`,
                    {
                        responseType: "blob",
                        signal: controller.signal
                    }
                );

                if (cancelled) return;

                objectUrl = URL.createObjectURL(
                    response.data
                );

                setPdfUrl(objectUrl);

            } catch (err) {

                if (!cancelled) {
                    setError(
                        "Unable to open this PDF. It may have been deleted or access is unavailable."
                    );
                }
            }
        }

        loadPdf();

        return () => {

            cancelled = true;
            controller.abort();

            if (objectUrl) {
                URL.revokeObjectURL(objectUrl);
            }
        };

    }, [source.document_id]);

    const page = Number(source.page_number);

    const validPage =
        Number.isInteger(page) && page > 0;

    const viewerUrl = pdfUrl
        ? pdfUrl + (validPage ? `#page=${page}` : "")
        : null;

    return (
        <dialog
            ref={dialogRef}
            className="pdf-preview-dialog"
            aria-label="PDF source preview"
            onCancel={(event) => {
                event.preventDefault();
                onClose();
            }}
        >

            <div className="pdf-preview-header">

                <div>
                    <h3>{source.filename}</h3>

                    <p>
                        {validPage
                            ? `Page ${page}`
                            : "Page unavailable"}
                        {" · "}
                        Source Document
                    </p>
                </div>

                <button
                    type="button"
                    className="pdf-close-btn"
                    onClick={onClose}
                    aria-label="Close PDF preview"
                >
                    <X size={22} />
                </button>

            </div>

            {error ? (

                <p className="pdf-preview-message">
                    {error}
                </p>

            ) : viewerUrl ? (

                <iframe
                    src={viewerUrl}
                    title={source.filename}
                    className="pdf-preview-frame"
                />

            ) : (

                <p className="pdf-preview-message">
                    Loading PDF...
                </p>

            )}

        </dialog>
    );
}

export default PdfPreview;