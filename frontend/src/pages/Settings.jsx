
import "../styles/dashboard.css";

function Settings() {
    return (
        <div className="page-container">

            <div className="page-header">
                <div>
                    <h1>Settings</h1>
                    <p>Manage your ChunkPilot AI application.</p>
                </div>
            </div>

            <div className="recent-section">
                <h2>General Settings</h2>
                <p>Application Name: ChunkPilot AI</p>
                <p>Application Type: Enterprise Knowledge Assistant</p>
            </div>

            <div className="recent-section" style={{ marginTop: "20px" }}>
                <h2>AI Configuration</h2>
                <p>AI Provider: Google Gemini</p>
                <p>Model: gemini-3.5-flash-lite</p>
            </div>

            <div className="recent-section" style={{ marginTop: "20px" }}>
                <h2>Knowledge Base</h2>
                <p>Vector Database: ChromaDB</p>
                <p>Embedding Model: all-MiniLM-L6-v2</p>
                <p>Metadata Database: PostgreSQL</p>
            </div>

        </div>
    );
}

export default Settings;
