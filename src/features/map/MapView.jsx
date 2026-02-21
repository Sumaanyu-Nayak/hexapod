import React, { useEffect } from 'react';
import { MapContainer, TileLayer, CircleMarker, Popup, Polyline, useMap } from 'react-leaflet';

const MapAutoTracker = ({ lat, lng }) => {
    const map = useMap();
    useEffect(() => {
        if (lat && lng) {
            // Snaps to the new micro-location
            map.panTo([lat, lng], { animate: true, duration: 0.25 });
        }
    }, [lat, lng, map]);
    return null;
};

export const MapView = ({ lat, lng, pathHistory }) => {
    const validLat = lat || 18.5204;
    const validLng = lng || 73.8567;

    return (
        <div className="w-full h-full rounded-b-xl overflow-hidden border-x border-b border-cyan-500/30 shadow-[0_10px_30px_rgba(0,0,0,0.5)]">
            <MapContainer
                center={[validLat, validLng]}
                zoom={22}
                style={{ height: '100%', width: '100%', background: '#0f172a' }}
                zoomControl={false}
            >
                {/* Swapped to Google Maps High-Res Satellite Tiles.
                  'lyrs=s' means Satellite only.
                  (Use 'lyrs=y' if you want Hybrid with street names).
                */}
                <TileLayer
                    url="https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}"
                    attribution="&copy; Google Maps"
                    // Google goes deeper than Esri, often up to native level 21
                    maxNativeZoom={21}
                    maxZoom={24}
                />

                <MapAutoTracker lat={validLat} lng={validLng} />

                {/* Micro-Movement Path */}
                {pathHistory && pathHistory.length > 1 && (
                    <Polyline
                        positions={pathHistory}
                        color="#06b6d4"
                        weight={3}
                        opacity={0.9}
                        lineCap="round"
                        lineJoin="round"
                    />
                )}

                {/* Hexapod Marker */}
                <CircleMarker
                    center={[validLat, validLng]}
                    pathOptions={{
                        color: '#ef4444',
                        fillColor: '#ef4444',
                        fillOpacity: 1,
                        weight: 2
                    }}
                    radius={5}
                >
                    <Popup className="bg-slate-900 text-cyan-50 border border-cyan-500 rounded-lg font-mono">
                        <div className="text-center p-1">
                            <div className="text-red-500 font-bold mb-1 tracking-widest text-[10px]">SAR-UNIT ACTIVE</div>
                            <div className="text-xs">Lat: {validLat.toFixed(6)}</div>
                            <div className="text-xs">Lng: {validLng.toFixed(6)}</div>
                        </div>
                    </Popup>
                </CircleMarker>
            </MapContainer>
        </div>
    );
};