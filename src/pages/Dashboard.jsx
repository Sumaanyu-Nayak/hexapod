import React from 'react';
import { CameraView } from '../features/camera/CameraView';
import { TelemetryPanel } from '../features/telemetry/TelemetryPanel';
import { Card } from '../components/Card';

export const Dashboard = ({ data }) => (
    <div className="max-w-screen-xl mx-auto p-4 grid grid-cols-1 lg:grid-cols-12 gap-4 h-full overflow-hidden text-white">
        <div className="lg:col-span-7 flex flex-col gap-3 h-full min-h-0">
            <div className="flex justify-between items-center bg-slate-900 border border-cyan-500/30 px-4 py-2 rounded-lg shrink-0">
                <h1 className="text-lg font-bold tracking-wider text-cyan-400">HX-POD COMMAND</h1>
                <span className="text-xs font-mono text-cyan-400 animate-pulse">{data?.status || 'ONLINE'}</span>
            </div>

            <Card title="Primary Optic Feed" className="flex-grow min-h-0">
                <CameraView />
            </Card>
        </div>

        <div className="lg:col-span-5 h-full min-h-0">
            <TelemetryPanel data={data} />
        </div>
    </div>
);