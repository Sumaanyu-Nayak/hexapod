import { useState, useEffect, useRef } from 'react';

export const useWebSocketData = () => {
    // State for standard UI elements (GPS, Status, Labels)
    const [data, setData] = useState({
        heading: 0,
        altitude: 0,
        pitch: 0,
        roll: 0,
        yaw: 0,
        lat: 18.5204,
        lng: 73.8567,
        status: 'OFFLINE'
    });

    // HIGH-FREQUENCY REF: No re-renders, direct memory access for 120Hz+
    const orientationRef = useRef({ pitch: 0, yaw: 0, roll: 0 });

    useEffect(() => {
        // Updated default port to 9000 as per your bridge documentation
        const endpoint = localStorage.getItem('hexapod_ws_endpoint') || 'ws://localhost:9000';
        const ws = new WebSocket(endpoint);

        ws.onopen = () => {
            setData(prev => ({ ...prev, status: 'CONNECTED' }));

            // Send subscription handshake for all required LCM channels
            const channels = [
                "/shatapadi/imu",
                "/shatapadi/gps_fix",
                "/shatapadi/compass"
            ];

            channels.forEach(ch => {
                ws.send(JSON.stringify({ path: "/subscribe", "channel": ch }));
            });
        };

        ws.onmessage = (event) => {
            try {
                const msg = JSON.parse(event.data);

                // Handle IMU Data (Pitch, Roll, Yaw)
                if (msg.path === "/shatapadi/imu") {
                    // 1. Update High-Freq Ref for the 3D Model (HexapodModel.jsx)
                    orientationRef.current = {
                        pitch: msg.data.pitch,
                        yaw: msg.data.yaw,
                        roll: msg.data.roll
                    };

                    // 2. Update React State for UI text labels (Orientation.jsx)
                    setData(prev => ({
                        ...prev,
                        pitch: msg.data.pitch,
                        yaw: msg.data.yaw,
                        roll: msg.data.roll
                    }));
                }
                // Handle GPS Data
                else if (msg.path === "/shatapadi/gps_fix") {
                    setData(prev => ({
                        ...prev,
                        lat: msg.data.latitude,
                        lng: msg.data.longitude,
                        altitude: msg.data.altitude_m
                    }));
                }
                // Handle Compass Data
                else if (msg.path === "/shatapadi/compass") {
                    setData(prev => ({
                        ...prev,
                        heading: msg.data.heading_deg
                    }));
                }
            } catch (error) {
                console.error("WebSocket Data parsing error:", error);
            }
        };

        ws.onclose = () => setData(prev => ({ ...prev, status: 'DISCONNECTED' }));
        return () => ws.close();
    }, []);

    return { data, orientationRef };
};