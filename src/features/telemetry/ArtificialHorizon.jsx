import React from 'react';

export const ArtificialHorizon = ({ pitch, roll }) => {
    const PITCH_MULTIPLIER = 3;

    const pitchLadder = [];
    for (let i = 40; i >= -40; i -= 10) {
        if (i === 0) continue;
        const isPositive = i > 0;
        pitchLadder.push(
            <div key={`pitch-${i}`} className="absolute left-1/2 -translate-x-1/2 flex items-center gap-2 pointer-events-none" style={{ top: `calc(50% - ${i * PITCH_MULTIPLIER}px)` }}>
                <span className="text-white font-mono text-[9px] w-4 text-right font-bold drop-shadow-md">{Math.abs(i)}</span>
                <div className="h-[2px] shadow-[0_1px_2px_rgba(0,0,0,0.5)]" style={{ width: '50px', background: isPositive ? 'white' : 'repeating-linear-gradient(to right, white, white 6px, transparent 6px, transparent 12px)' }} />
                <span className="text-white font-mono text-[9px] w-4 text-left font-bold drop-shadow-md">{Math.abs(i)}</span>
            </div>
        );
    }

    // Safely format pitch and roll to 1 decimal place to prevent UI stretching
    const displayPitch = Number(pitch || 0).toFixed(1);
    const displayRoll = Number(roll || 0).toFixed(1);

    return (
        <div className="flex flex-col items-center justify-between w-full h-full min-h-0 gap-2 pb-1">
            <div className="relative w-full max-w-[180px] flex-1 min-h-[100px] rounded-2xl border-4 border-slate-800 bg-black overflow-hidden shadow-[0_0_20px_rgba(0,0,0,0.8)_inset,0_0_15px_rgba(6,182,212,0.1)] flex items-center justify-center">
                <div className="absolute w-[300%] h-[300%] transition-transform duration-300 ease-out flex flex-col items-center justify-center" style={{ transform: `rotate(${-roll}deg) translateY(${pitch * PITCH_MULTIPLIER}px)` }}>
                    <div className="w-full h-1/2 bg-gradient-to-t from-[#2563eb] to-[#1e3a8a]" />
                    <div className="w-full h-1 bg-white shadow-[0_0_10px_white]" />
                    <div className="w-full h-1/2 bg-gradient-to-b from-[#92400e] to-[#451a03]" />
                    {pitchLadder}
                </div>
                <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 flex items-center justify-center pointer-events-none z-20 drop-shadow-[0_0_5px_rgba(34,211,238,1)]">
                    <div className="w-8 h-1 bg-cyan-400 rounded-l-sm" />
                    <div className="w-3 h-3 rounded-full border-2 border-cyan-400 mx-1 flex items-center justify-center relative">
                        <div className="w-1 h-1 bg-red-500 rounded-full" />
                        <div className="absolute -top-2 w-1 h-2 bg-cyan-400" />
                    </div>
                    <div className="w-8 h-1 bg-cyan-400 rounded-r-sm" />
                </div>
                <div className="absolute inset-0 bg-gradient-to-tr from-transparent via-white/5 to-white/10 pointer-events-none" />
                <div className="absolute inset-0 shadow-[0_0_25px_rgba(0,0,0,0.8)_inset] pointer-events-none rounded-xl" />
            </div>

            <div className="flex gap-3 bg-slate-950 px-4 py-1.5 rounded-lg border border-cyan-900/60 shadow-[0_0_15px_rgba(6,182,212,0.15)_inset] shrink-0">
                <div className="flex flex-col items-center w-14">
                    {/* Display the rounded pitch */}
                    <div className="font-mono text-lg font-bold text-white tracking-wider">{pitch > 0 ? '+' : ''}{displayPitch}°</div>
                    <div className="text-[8px] text-cyan-600 font-mono tracking-widest mt-0.5">PITCH</div>
                </div>
                <div className="w-[1px] bg-cyan-900/50 my-1" />
                <div className="flex flex-col items-center w-14">
                    {/* Display the rounded roll */}
                    <div className="font-mono text-lg font-bold text-white tracking-wider">{roll > 0 ? '+' : ''}{displayRoll}°</div>
                    <div className="text-[8px] text-cyan-600 font-mono tracking-widest mt-0.5">ROLL</div>
                </div>
            </div>
        </div>
    );
};