import React, { useState, useEffect } from 'react';
import { Card } from '../components/Card';

export const Settings = () => {
    const [wsUrl, setWsUrl] = useState('ws://192.168.1.100:8080/telemetry');
    const [cameraUrl, setCameraUrl] = useState('http://192.168.1.100:8081/stream'); // Default stream URL
    const [isSaved, setIsSaved] = useState(false);

    // Load saved URLs when the page opens
    useEffect(() => {
        const savedWsUrl = localStorage.getItem('hexapod_ws_endpoint');
        const savedCamUrl = localStorage.getItem('hexapod_camera_url');
        if (savedWsUrl) setWsUrl(savedWsUrl);
        if (savedCamUrl) setCameraUrl(savedCamUrl);
    }, []);

    const handleSave = () => {
        // Save both URLs to browser storage
        localStorage.setItem('hexapod_ws_endpoint', wsUrl);
        localStorage.setItem('hexapod_camera_url', cameraUrl);

        setIsSaved(true);
        setTimeout(() => setIsSaved(false), 2000);

        // Reload to apply changes across the app
        setTimeout(() => window.location.reload(), 500);
    };

    return (
        <div className="max-w-screen-md mx-auto p-4 h-full min-h-0">
            <Card title="System Settings">
                <div className="space-y-6">
                    {/* Telemetry Setting */}
                    <div className="flex items-center justify-between p-3 bg-slate-950 border border-slate-800 rounded">
                        <div>
                            <h3 className="text-cyan-400 font-medium">WebSocket API Endpoint</h3>
                            <p className="text-xs text-slate-500">Server address for live telemetry</p>
                        </div>
                        <input
                            type="text"
                            value={wsUrl}
                            onChange={(e) => setWsUrl(e.target.value)}
                            className="bg-slate-900 border border-cyan-900 text-cyan-100 text-sm rounded focus:ring-cyan-500 focus:border-cyan-500 block p-2 w-64 outline-none"
                        />
                    </div>

                    {/* Camera Setting */}
                    <div className="flex items-center justify-between p-3 bg-slate-950 border border-slate-800 rounded">
                        <div>
                            <h3 className="text-cyan-400 font-medium">Camera Stream URL</h3>
                            <p className="text-xs text-slate-500">Source URL for the primary optic feed</p>
                        </div>
                        <input
                            type="text"
                            value={cameraUrl}
                            onChange={(e) => setCameraUrl(e.target.value)}
                            className="bg-slate-900 border border-cyan-900 text-cyan-100 text-sm rounded focus:ring-cyan-500 focus:border-cyan-500 block p-2 w-64 outline-none"
                        />
                    </div>

                    <button
                        onClick={handleSave}
                        className={`w-full font-bold py-2 rounded transition-all duration-300 ${
                            isSaved
                                ? 'bg-green-600/50 border border-green-400 text-green-300'
                                : 'bg-cyan-900/30 hover:bg-cyan-800/50 border border-cyan-500/50 text-cyan-300'
                        }`}
                    >
                        {isSaved ? 'CONFIGURATION SAVED!' : 'SAVE CONFIGURATION'}
                    </button>
                </div>
            </Card>
        </div>
    );
};