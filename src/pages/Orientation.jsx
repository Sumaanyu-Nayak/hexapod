import React from 'react';
import { OrientationViewer } from '../features/orientation/OrientationViewer';

export const Orientation = ({ data, orientationRef }) => (
    <div className="p-4 h-full max-w-screen-xl mx-auto flex flex-col min-h-0">
        <div className="bg-slate-900 border border-cyan-500/30 px-4 py-2 rounded-t-lg flex justify-between items-center z-10 shrink-0">
            <h2 className="font-semibold text-cyan-400 tracking-wider">3D SPATIAL ORIENTATION</h2>
            <div className="flex gap-4 font-mono text-xs text-slate-400">
                <span className="bg-slate-950 px-2 py-1 rounded border border-slate-800">
                    PITCH: <span className="text-cyan-400">{data?.pitch?.toFixed(1) || 0}°</span>
                </span>
                <span className="bg-slate-950 px-2 py-1 rounded border border-slate-800">
                    YAW: <span className="text-cyan-400">{data?.yaw?.toFixed(1) || 0}°</span>
                </span>
                <span className="bg-slate-950 px-2 py-1 rounded border border-slate-800">
                    ROLL: <span className="text-cyan-400">{data?.roll?.toFixed(1) || 0}°</span>
                </span>
            </div>
        </div>

        {/* flex-1 and min-h-0 are critical here so Canvas can size itself properly */}
        <div className="flex-1 relative border-x border-b border-cyan-500/20 rounded-b-lg overflow-hidden min-h-0">
            <OrientationViewer orientationRef={orientationRef} />
        </div>
    </div>
);