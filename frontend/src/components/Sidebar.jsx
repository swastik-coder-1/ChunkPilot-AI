
import "../styles/sidebar.css";
import { NavLink } from "react-router-dom";
import {
    LayoutDashboard,
    MessageSquare,
    FileText,
    Settings,
    BrainCircuit,
    History
} from "lucide-react";
function Sidebar() {
    return (
        <aside className="sidebar">

            <div className="brand">
                <BrainCircuit size={28} />
                <h2>ChunkPilot AI</h2>
            </div>

            <p className="menu-heading">WORKSPACE</p>

            <nav>
                <NavLink to="/" end className="nav-item">
                    <LayoutDashboard size={19} />
                    Dashboard
                </NavLink>

                <NavLink to="/chat" className="nav-item">
                    <MessageSquare size={19} />
                    AI Assistant
                </NavLink>

                <NavLink to="/documents" className="nav-item">
                    <FileText size={19} />
                    Documents
                </NavLink>

                <NavLink to="/history" className="nav-item">
                    <History size={19} />
                    Question History
                </NavLink>

                <NavLink to="/settings" className="nav-item">
                    <Settings size={19}/>
                    Settings
                </NavLink>
            </nav>

            <div className="sidebar-bottom">
                

                <div className="user-profile">
                    <div className="avatar">SD</div>
                    <div>
                        <h4>Admin User</h4>
                        <p>Workspace Admin</p>
                    </div>
                </div>
            </div>

        </aside>
    );
}

export default Sidebar;
