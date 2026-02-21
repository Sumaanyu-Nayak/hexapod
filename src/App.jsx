import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';

// Import your live WebSocket hook
import { useWebSocketData } from './hooks/useWebSocketData.js';

import { Sidebar } from './components/Sidebar.jsx';
import { Home } from './pages/Home.jsx';
import { Dashboard } from './pages/Dashboard.jsx';
import { Map } from './pages/Map.jsx';
import { Orientation } from './pages/Orientation.jsx';
import { Settings } from './pages/Settings.jsx';

function App() {
    // 🔥 THIS IS THE MAGIC! Pulling live data and the high-speed ref straight from your Python server
    const { data, orientationRef } = useWebSocketData();

    return (
        <Router>
            <div className="flex h-screen bg-[#0f141e] text-slate-300 overflow-hidden font-sans w-full">

                <Sidebar />

                <main className="flex-1 relative h-full w-full">
                    <Routes>
                        <Route path="/" element={<Home />} />
                        {/* Passing the LIVE data to the Dashboard and Map */}
                        <Route path="/dashboard" element={<Dashboard data={data} />} />
                        <Route path="/map" element={<Map data={data} />} />
                        {/* Passing the LIVE data and the LIVE ref to the 3D Orientation */}
                        <Route path="/orientation" element={<Orientation data={data} orientationRef={orientationRef} />} />
                        <Route path="/settings" element={<Settings />} />
                    </Routes>
                </main>

            </div>
        </Router>
    );
}

export default App;