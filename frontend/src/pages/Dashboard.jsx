import { useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";
import {
    getDocuments,
    getQuestionCount
} from "../services/api";
import "../styles/dashboard.css";

function Dashboard() {
    const navigate = useNavigate();
const [documents, setDocuments] = useState([]);
const [loading, setLoading] = useState(true);
const [questionCount, setQuestionCount] = useState(0);
useEffect(() => {
    
    getDocuments()
        .then(data => {
            setDocuments(data);
        })
        .catch(error => {
            console.error("Could not load dashboard documents:", error);
        })
        .finally(() => {
            setLoading(false);
        });
    getQuestionCount()
        .then(data => {
         setQuestionCount(data.total_questions);
        })
        .catch(error => {
            console.error("Could not load question count:", error);
        });
}, []);
    const totalChunks = documents.reduce(
    (total, doc) => total + (doc.chunks || 0),
    0
);

const stats = [
    {
        title: "Total Documents",
        value: documents.length,
        description: "Documents uploaded"
    },
    {
        title: "Total Chunks",
        value: totalChunks,
        description: "Chunks indexed"
    },
    {
    title: "Questions Asked",
    value: questionCount,
    description: "Total queries"
    },
    {
        title: "System Status",
        value: "Active",
        description: "RAG pipeline"
    }
];

    

    return (
        <div>

            <div className="page-header">
                <div>
                    <h1>Dashboard</h1>
                    <p>Welcome back! Here's your knowledge overview.</p>
                </div>

                <button
    className="primary-btn"
    onClick={() => navigate("/documents")}
>
    + Upload Document
</button>
            </div>

            <div className="stats-grid">

                {stats.map((stat, index) => (
                    <div className="stat-card" key={index}>
                        <p>{stat.title}</p>
                        <h2>{stat.value}</h2>
                        <span>{stat.description}</span>
                    </div>
                ))}

            </div>

            <div className="recent-section">

                <div className="section-heading">
                    <h2>Recent Documents</h2>
                    <span
    onClick={() => navigate("/documents")}
    style={{ cursor: "pointer" }}
>
    View all
</span>
                </div>

                {loading ? (
    <p>Loading documents...</p>
) : documents.length === 0 ? (
    <p>No documents uploaded yet.</p>
) : (
    documents.slice(0, 5).map(doc => (
        <div
            className="document-row"
            key={doc.document_id}
        >
            <div className="file-icon">PDF</div>

            <div className="file-info">
                <h4>{doc.filename}</h4>
                <p>
                    Uploaded: {doc.uploaded_at
                        ? new Date(doc.uploaded_at).toLocaleDateString("en-IN")
                        : "Date unavailable"}
                </p>
            </div>

            <span className="file-size">
                {doc.chunks} chunks
            </span>
        </div>
    ))
)}

            </div>

        </div>
    );
}

export default Dashboard;
