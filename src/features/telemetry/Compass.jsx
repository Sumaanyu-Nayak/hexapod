import React from 'react';

export const Compass = ({ heading }) => {
    const ticks = [];
    for (let i = 0; i < 360; i += 5) {
        const isMajor = i % 30 === 0;
        ticks.push(
            <div key={`tick-${i}`} className="absolute top-1/2 left-1/2 w-0 h-0" style={{ transform: `rotate(${i}deg)` }}>
                <div
                    className={`absolute left-1/2 -translate-x-1/2 ${isMajor ? 'w-[2px] h-3 bg-cyan-300 shadow-[0_0_5px_#22d3ee]' : 'w-[1px] h-1.5 bg-cyan-700'}`}
                    style={{ top: '-85px' }}
                />
            </div>
        );
    }

    const labels = [];
    for (let i = 0; i < 360; i += 30) {
        let text = `${i}°`;
        if (i === 0) text = 'N';
        if (i === 90) text = 'E';
        if (i === 180) text = 'S';
        if (i === 270) text = 'W';

        const isCardinal = i % 90 === 0;
        labels.push(
            <div key={`label-${i}`} className="absolute top-1/2 left-1/2 w-0 h-0" style={{ transform: `rotate(${i}deg)` }}>
                <div
                    className="absolute left-1/2 top-1/2 flex flex-col items-center justify-center w-8 h-8"
                    style={{ transform: `translate(-50%, -50%) translateY(-60px) rotate(${-i + heading}deg)` }}
                >
                    {i === 0 && <div className="w-0 h-0 border-l-[4px] border-l-transparent border-r-[4px] border-r-transparent border-b-[5px] border-b-red-500" />}
                    <span className={`font-mono ${isCardinal ? 'text-cyan-50 font-bold text-base drop-shadow-[0_0_5px_#22d3ee]' : 'text-cyan-500 text-[10px]'}`}>
                        {text}
                    </span>
                </div>
            </div>
        );
    }

    // Safely format the heading to 1 decimal place
    const displayHeading = Number(heading || 0).toFixed(1);

    return (
        <div className="flex flex-col items-center w-full">
            <div className="relative w-48 h-48 rounded-full border-4 border-slate-800 bg-[#020617] flex items-center justify-center mb-3 mt-1 shadow-[0_0_30px_rgba(0,0,0,0.8)_inset,0_0_15px_rgba(6,182,212,0.1)] overflow-hidden">
                <div className="absolute top-0 left-1/2 -translate-x-1/2 z-30 flex flex-col items-center drop-shadow-[0_0_8px_rgba(255,255,255,0.8)]">
                    <div className="w-0 h-0 border-l-[6px] border-l-transparent border-r-[6px] border-r-transparent border-t-[12px] border-t-white" />
                </div>
                <div className="absolute inset-0 transition-transform duration-300 ease-out" style={{ transform: `rotate(${-heading}deg)` }}>
                    {ticks}
                    {labels}
                    <div className="absolute inset-0 flex items-center justify-center pointer-events-none opacity-20">
                        <div className="w-full h-[1px] bg-cyan-400" />
                        <div className="absolute h-full w-[1px] bg-cyan-400" />
                        <div className="absolute w-10 h-10 rounded-full border border-cyan-400" />
                    </div>
                </div>
                <div className="absolute inset-0 rounded-full bg-gradient-to-tr from-transparent via-white/5 to-white/10 pointer-events-none" />
            </div>

            <div className="flex flex-col items-center bg-slate-950 px-6 py-1.5 rounded-lg border border-cyan-900/60 shadow-[0_0_15px_rgba(6,182,212,0.15)_inset]">
                <div className="font-mono text-2xl font-bold text-white tracking-wider drop-shadow-[0_0_8px_rgba(255,255,255,0.4)]">
                    {/* Display the rounded number */}
                    {displayHeading.padStart(5, '0')}°
                </div>
                <div className="text-[9px] text-cyan-600 font-mono tracking-widest mt-0.5">HEADING</div>
            </div>
        </div>
    );
};