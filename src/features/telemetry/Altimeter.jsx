import React from 'react';

export const Altimeter = ({ altitude }) => {
    const PXP_METER = 4;
    const ticks = [];
    const baseAlt = Math.floor(altitude / 10) * 10;

    for (let i = baseAlt + 100; i >= baseAlt - 100; i -= 10) {
        const offsetMeters = altitude - i;
        const offsetPx = offsetMeters * PXP_METER;
        const isMajor = i % 50 === 0;

        ticks.push(
            <div key={`alt-${i}`} className="absolute right-0 w-full flex items-center justify-end gap-2 pr-2 transition-transform duration-300 ease-out" style={{ top: `calc(50% + ${offsetPx}px)`, transform: 'translateY(-50%)' }}>
                <span className={`font-mono ${isMajor ? 'text-cyan-100 font-bold text-xs drop-shadow-[0_0_5px_#22d3ee]' : 'text-cyan-500 text-[10px]'}`}>{i}</span>
                <div className={`h-[2px] ${isMajor ? 'w-5 bg-cyan-300 shadow-[0_0_5px_#22d3ee]' : 'w-2 bg-cyan-700'}`} />
            </div>
        );
    }

    return (
        // Shared 'h-full min-h-0' container layout
        <div className="flex flex-col items-center justify-between w-full h-full min-h-0 gap-2 pb-1">

            {/* 'flex-1' allows the tape housing to dynamically resize */}
            <div className="relative w-full max-w-[180px] flex-1 min-h-[100px] rounded-2xl border-4 border-slate-800 bg-black overflow-hidden shadow-[0_0_20px_rgba(0,0,0,0.8)_inset,0_0_15px_rgba(6,182,212,0.1)] flex items-center justify-center">
                <div className="absolute inset-0">{ticks}</div>
                <div className="absolute top-1/2 left-0 w-full -translate-y-1/2 h-8 bg-cyan-900/40 border-y border-cyan-400/30 flex items-center pointer-events-none z-20 backdrop-blur-[1px]">
                    <div className="w-1.5 h-full bg-cyan-400" />
                    <div className="ml-2 font-mono text-xl font-bold text-white tracking-wider drop-shadow-[0_0_8px_rgba(255,255,255,0.8)]">{Math.round(altitude)}</div>
                    <div className="absolute right-0 w-6 h-[2px] bg-cyan-400 shadow-[0_0_5px_#22d3ee]" />
                </div>
                <div className="absolute inset-0 bg-gradient-to-b from-black via-transparent to-black pointer-events-none opacity-80" />
                <div className="absolute inset-0 bg-gradient-to-tr from-transparent via-white/5 to-white/10 pointer-events-none" />
            </div>

            <div className="flex flex-col items-center bg-slate-950 px-8 py-2 rounded-lg border border-cyan-900/60 shadow-[0_0_15px_rgba(6,182,212,0.15)_inset] shrink-0">
                <div className="text-[10px] text-cyan-600 font-mono tracking-widest mt-0.5">ALTITUDE (M)</div>
            </div>
        </div>
    );
};