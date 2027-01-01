import "../styles/sidebar.css";
import { NavLink } from "react-router-dom";

import {
    LayoutDashboard,
    MessageSquare,
    FileText,
    Settings,
    BrainCircuit,
    History,
    Users
} from "lucide-react";

function Sidebar({ user }) {

    const isAdmin = user?.role === "admin";

    const initials = user?.email
        ? user.email.substring(0, 2).toUpperCase()
        : "U";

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

                {isAdmin && (
                    <NavLink
                        to="/admin/users"
                        className="nav-item"
                    >
                        <Users size={19} />
                        User Management
                    </NavLink>
                )}

                <NavLink to="/settings" className="nav-item">
                    <Settings size={19} />
                    Settings
                </NavLink>
            </nav>

            <div className="sidebar-bottom">

                <div className="user-profile">
                    <div className="avatar">
                        {initials}
                    </div>

                    <div>
                        <h4 title={user?.email}>
                            {user?.email || "User"}
                        </h4>

                        <p>
                            {isAdmin
                                ? "Workspace Admin"
                                : "Workspace Member"}
                        </p>
                    </div>
                </div>

            </div>

        </aside>
    );
}

export default Sidebar;