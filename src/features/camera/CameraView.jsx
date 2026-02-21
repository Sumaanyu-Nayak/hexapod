import React, { useState, useEffect, useRef } from 'react';

export const CameraView = () => {
    const imgRef = useRef(null);
    const [status, setStatus] = useState('CONNECTING');
    const [error, setError] = useState(false);

    useEffect(() => {
        let ws;
        let lastUrl = null;
        let reconnectTimeout;

        const connectCamera = () => {
            // Using your specific hardware IP
            const savedUrl = 'ws://192.168.0.115:8885/ws';
            ws = new WebSocket(savedUrl);
            ws.binaryType = "arraybuffer";

            ws.onopen = () => {
                console.log("Camera Feed Connected");
                setStatus('CONNECTED');
                setError(false);
            };

            ws.onmessage = (event) => {
                // Failsafe: Don't process if the component unmounted
                if (!imgRef.current) return;

                const blob = new Blob([event.data], { type: "image/jpeg" });
                const url = URL.createObjectURL(blob);

                if (lastUrl) {
                    URL.revokeObjectURL(lastUrl);
                }

                imgRef.current.src = url;
                lastUrl = url;
            };

            ws.onerror = (e) => {
                console.error("Camera Feed Error", e);
                setError(true);
                setStatus('ERROR');
            };

            ws.onclose = () => {
                console.log("Camera Feed Disconnected. Retrying in 3s...");
                setStatus('DISCONNECTED');
                setError(true);

                // 🔄 Auto-Reconnect Loop
                reconnectTimeout = setTimeout(connectCamera, 3000);
            };
        };

        // Start initial connection
        connectCamera();

        // 🧹 Strict Mode Cleanup
        return () => {
            clearTimeout(reconnectTimeout); // Stop the retry loop if we leave the page

            if (ws) {
                // Strip the listeners so they don't fire on a dead socket
                ws.onopen = null;
                ws.onmessage = null;
                ws.onerror = null;
                ws.onclose = null;

                // Only close if it actually opened or is currently trying to open
                if (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING) {
                    ws.close();
                }
            }
            if (lastUrl) URL.revokeObjectURL(lastUrl);
        };
    }, []);

    return (
        <div className="w-full h-full min-h-[300px] bg-black rounded-lg relative overflow-hidden flex items-center justify-center border border-slate-700">

            {/* Real-time Video Stream */}
            {!error ? (
                <img
                    ref={imgRef}
                    alt="Optic Feed"
                    decoding="sync"
                    className="w-full h-full object-contain image-render-pixelated"
                />
            ) : (
                <div className="z-10 text-cyan-500/70 font-mono flex flex-col items-center animate-pulse">
                    <span className="text-xl">SIGNAL LOST</span>
                    <span className="text-sm mt-2">RECONNECTING FEED...</span>
                </div>
            )}

            {/* Tactical HUD Overlay */}
            <div className="absolute inset-0 flex items-center justify-center opacity-30 pointer-events-none">
                <div className="w-64 h-64 border-2 border-cyan-500 rounded-full flex items-center justify-center">
                    <div className="w-full h-[1px] bg-cyan-500 absolute"></div>
                    <div className="h-full w-[1px] bg-cyan-500 absolute"></div>
                </div>
            </div>

            <div className="absolute top-4 left-4 text-cyan-400 font-mono text-xs z-20">
                HEXAPOD : {status}
            </div>

            {/* Low-latency status indicator */}
            <div className="absolute bottom-4 right-4 flex items-center gap-2">
                <div className={`w-2 h-2 rounded-full shadow-[0_0_8px] ${
                    status === 'CONNECTED' ? 'bg-green-500 shadow-green-500/80' :
                        status === 'CONNECTING' ? 'bg-yellow-500 shadow-yellow-500/80' :
                            'bg-red-500 shadow-red-500/80'
                }`}></div>
                <span className="text-[10px] text-cyan-400 font-mono uppercase">{status}</span>
            </div>
        </div>
    );
};