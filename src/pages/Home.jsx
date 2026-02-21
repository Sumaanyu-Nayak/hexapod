import React from 'react';
import '@google/model-viewer';
import { HomeBackground } from '../components/HomeBackground.jsx';
import { useWebSocketData } from '../hooks/useWebSocketData.js';

export const Home = () => {
    const { data } = useWebSocketData();

    return (
        <div className="flex-1 relative w-full h-full text-white overflow-hidden bg-[#0f141e]">
            <HomeBackground />

            {/* UI Content Overlay */}
            <div className="relative z-10 p-8 flex flex-col w-full h-full overflow-y-auto pointer-events-none">

                {/* Tactical Header */}
                <header className="flex justify-between items-center mb-8 pointer-events-auto shrink-0">
                    <div className="flex flex-col relative">
                        <div className="absolute -left-4 top-0 bottom-0 w-1 bg-red-600 shadow-[0_0_15px_#dc2626]" />
                        <h1 className="text-4xl font-black tracking-[0.2em] text-white uppercase italic">
                            SHATAPADI
                        </h1>
                        <div className="flex items-center gap-2 mt-1">
                            <span className="relative flex h-2 w-2">
                                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
                                <span className="relative inline-flex rounded-full h-2 w-2 bg-red-600"></span>
                            </span>
                            <p className="text-[15px] text-red-500/80 tracking-[0.2em] font-black uppercase italic">
                                Where Wheels Fail, We Walk.
                            </p>
                        </div>
                    </div>

                    {/* Mission Status Tab */}
                    <div className="flex gap-6 bg-[#1e2633]/30 px-6 py-3 rounded-xl border border-white/5 backdrop-blur-sm text-white shadow-2xl font-mono">
                        <span className="flex items-center gap-2">
                            <span className="opacity-40 text-[12px] font-bold uppercase">Battery:</span>
                            <span className="text-green-500 font-bold">{data?.battery || 0}%</span>
                        </span>
                        <span className="flex items-center gap-2 border-l border-white/10 pl-4">
                            <span className="opacity-40 text-[12px] font-bold uppercase">GPS:</span>
                            <span className={data?.lat ? 'text-blue-400 font-bold' : 'text-red-500 font-bold animate-pulse'}>
                                {data?.lat ? 'LOCKED' : 'SEARCHING...'}
                            </span>
                        </span>
                        <span className="flex items-center gap-2 border-l border-white/10 pl-4">
                            <span className="opacity-40 text-[12px] font-bold uppercase">Hexapod:</span>
                            <span className={data?.status === 'CONNECTED' ? 'text-green-500 font-bold' : 'text-red-500 font-bold animate-pulse'}>
                                {data?.status || 'OFFLINE'}
                            </span>
                        </span>
                    </div>
                </header>

                {/* Main Content Area - flex-1 ensures it takes all available height */}
                <div className="flex-1 flex gap-8 flex-col lg:flex-row min-h-0">

                    {/* LEFT COLUMN: Increased width and space-between to align with model height */}
                    <div className="flex flex-col justify-between w-full lg:w-[500px] shrink-0 pointer-events-auto pb-2">

                        {/* 1. Problem Statement */}
                        <div className="bg-red-950/20 backdrop-blur-md border border-red-500/30 rounded-2xl p-6 shadow-lg">
                            <h4 className="text-[12px] text-red-500 mb-3 font-bold tracking-widest uppercase">Problem Statement</h4>
                            <p className="text-[14px] text-slate-200 leading-relaxed italic">
                                In disaster zones like earthquakes, wheeled robots fail on uneven debris.
                                Human rescue is risky and time-sensitive. SHATAPADI solves the need for safe,
                                real-time exploration in hazardous, unreachable areas.
                            </p>
                        </div>

                        {/* 2. System Overview */}
                        <div className="bg-[#1e2633]/50 backdrop-blur-md border border-white/10 rounded-2xl p-6 shadow-lg">
                            <h4 className="text-[12px] text-[#4df0e3] mb-3 font-bold tracking-widest uppercase">System Functionality</h4>
                            <p className="text-[14px] text-slate-200 leading-relaxed">
                                SHATAPADI is a hexapod engineered for extreme terrain. It transmits live
                                obstacle detection, environmental conditions, and spatial coordinates to
                                this command dashboard via high-frequency WebSockets.
                            </p>
                        </div>

                        {/* 3. Key Features Grid - Larger padding and text */}
                        <div className="grid grid-cols-2 gap-4">
                            <div className="bg-blue-500/10 border border-blue-500/20 rounded-xl p-4 shadow-sm">
                                <h5 className="text-[14px] font-bold text-blue-400 uppercase mb-2">Navigation</h5>
                                <p className="text-[15px] text-slate-400">LiDAR Obstacle Detection</p>
                            </div>
                            <div className="bg-green-500/10 border border-green-500/20 rounded-xl p-4 shadow-sm">
                                <h5 className="text-[14px] font-bold text-green-400 uppercase mb-2">Monitoring</h5>
                                <p className="text-[15px] text-slate-400">Real-time Web Dashboard</p>
                            </div>
                            <div className="bg-purple-500/10 border border-purple-500/20 rounded-xl p-4 shadow-sm">
                                <h5 className="text-[14px] font-bold text-purple-400 uppercase mb-2">Stability</h5>
                                <p className="text-[15px] text-slate-400">Stable Hexapod Kinematics</p>
                            </div>
                            <div className="bg-orange-500/10 border border-orange-500/20 rounded-xl p-4 shadow-sm">
                                <h5 className="text-[14px] font-bold text-orange-400 uppercase mb-2">Control</h5>
                                <p className="text-[15px] text-slate-400">Manual & Autonomous</p>
                            </div>
                        </div>
                    </div>

                    {/* RIGHT COLUMN: CENTRAL VISUALIZER - Height remains the anchor */}
                    <div className="flex-1 relative flex justify-center items-center bg-[#1e2633]/30 border border-white/5 rounded-3xl overflow-hidden min-h-[500px] pointer-events-auto backdrop-blur-sm shadow-2xl">
                        <model-viewer
                            src="/hexapod.glb"
                            camera-controls
                            auto-rotate
                            rotation-per-second="30deg"
                            className="w-full h-full z-[5] outline-none"
                            exposure="1.2"
                            shadow-intensity="2"
                        ></model-viewer>
                    </div>
                </div>
            </div>
        </div>
    );
};