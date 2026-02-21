import React, { useState, useEffect } from 'react';
import { MapView } from '../features/map/MapView';

export const Map = ({ data }) => {
    const [pathHistory, setPathHistory] = useState([]);

    useEffect(() => {
        if (data?.lat && data?.lng && data?.status === 'CONNECTED') {
            setPathHistory(prev => {
                const lastPos = prev[prev.length - 1];

                // Track down to 7 decimal places (approx ~1.1 centimeter precision)
                // This ensures even tiny steps are plotted, but ignores pure 0-movement
                if (lastPos &&
                    lastPos[0].toFixed(7) === data.lat.toFixed(7) &&
                    lastPos[1].toFixed(7) === data.lng.toFixed(7)) {
                    return prev;
                }

                return [...prev, [data.lat, data.lng]];
            });
        }
    }, [data?.lat, data?.lng, data?.status]);

    return (
        <div className="p-4 h-full max-w-screen-2xl mx-auto flex flex-col min-h-0">
            <div className="bg-slate-900 border-x border-t border-cyan-500/30 px-6 py-3 rounded-t-xl flex justify-between items-center shadow-lg z-10 shrink-0">
                <div className="flex items-center gap-3">
                    <span className="w-3 h-3 rounded-full bg-red-600 animate-pulse shadow-[0_0_10px_#dc2626]"></span>
                    <h2 className="font-bold text-cyan-400 tracking-[0.2em] uppercase text-sm">Micro-Movement Tracking</h2>
                </div>
                <div className="flex gap-4 font-mono text-xs">
                    <span className="bg-slate-950 px-3 py-1.5 rounded-lg border border-slate-800 text-slate-400 shadow-inner">
                        STATUS: <span className={data?.status === 'CONNECTED' ? 'text-green-500' : 'text-red-500'}>{data?.status || 'OFFLINE'}</span>
                    </span>
                    <span className="bg-slate-950 px-3 py-1.5 rounded-lg border border-slate-800 text-slate-400 shadow-inner">
                        GPS: <span className="text-cyan-400">{data?.lat?.toFixed(6) || '0.000000'}, {data?.lng?.toFixed(6) || '0.000000'}</span>
                    </span>
                </div>
            </div>

            <div className="flex-1 min-h-0 w-full relative">
                <MapView lat={data?.lat} lng={data?.lng} pathHistory={pathHistory} />
            </div>
        </div>
    );
};