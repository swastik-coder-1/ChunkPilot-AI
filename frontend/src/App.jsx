
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { lazy, Suspense } from "react";

import Sidebar from "./components/Sidebar";

const Dashboard = lazy(() => import("./pages/Dashboard"));
const Documents = lazy(() => import("./pages/Documents"));
const Chat = lazy(() => import("./pages/Chat"));
const QuestionHistory = lazy(() => import("./pages/QuestionHistory"));
const Settings = lazy(() => import("./pages/Settings"));

function App() {
    return (
        <BrowserRouter>
            <div className="app-layout">

                <Sidebar />

                <main className="main-content">
                    <Suspense fallback={<p>Loading page...</p>}>
                        <Routes>
                            <Route path="/" element={<Dashboard />} />
                            <Route path="/documents" element={<Documents />} />
                            <Route path="/chat" element={<Chat />} />
                            <Route path="/history" element={<QuestionHistory />} />
                            <Route path="/settings" element={<Settings />} />
                        </Routes>
                    </Suspense>
                </main>

            </div>
        </BrowserRouter>
    );
}

export default App;
