import React from 'react';

export const Card = ({ children, className = '', title }) => {
    return (
        <div className={`bg-slate-900 border border-cyan-500/30 rounded-xl shadow-[0_0_15px_rgba(6,182,212,0.1)] flex flex-col overflow-hidden ${className}`}>
            {title && (
                <div className="bg-slate-800/80 px-3 py-1.5 border-b border-cyan-500/30 font-semibold tracking-wider text-xs text-cyan-400 uppercase">
                    {title}
                </div>
            )}
            <div className="p-3 flex-grow flex flex-col items-center justify-center">
                {children}
            </div>
        </div>
    );
};