import React from 'react';
import { Link, useLocation } from 'react-router-dom';

export const Sidebar = () => {
    const location = useLocation();

    const isActive = (path) => location.pathname === path;

    return (
        <nav className="w-20 bg-[#161c27] flex flex-col items-center py-5 justify-between border-r border-white/5 z-20 shrink-0 h-full">
            <div className="text-2xl"></div>
            <div className="flex flex-col gap-10">
                <Link
                    to="/"
                    className={`text-2xl transition-all duration-300 ${isActive('/') ? 'opacity-100 text-[#4df0e3] [text-shadow:0_0_10px_#4df0e3]' : 'opacity-50 hover:opacity-100 hover:text-[#4df0e3] hover:[text-shadow:0_0_10px_#4df0e3]'}`}
                    title="Command Home"
                >
                    🌐
                </Link>
                <Link
                    to="/dashboard"
                    className={`text-2xl transition-all duration-300 ${isActive('/dashboard') ? 'opacity-100 text-[#4df0e3] [text-shadow:0_0_10px_#4df0e3]' : 'opacity-50 hover:opacity-100 hover:text-[#4df0e3] hover:[text-shadow:0_0_10px_#4df0e3]'}`}
                    title="3D Dashboard"
                >
                    🖥️
                </Link>
                <Link
                    to="/map"
                    className={`text-2xl transition-all duration-300 ${isActive('/map') ? 'opacity-100 text-[#4df0e3] [text-shadow:0_0_10px_#4df0e3]' : 'opacity-50 hover:opacity-100 hover:text-[#4df0e3] hover:[text-shadow:0_0_10px_#4df0e3]'}`}
                    title="Map"
                >
                    🗺️
                </Link>
                <Link
                    to="/orientation"
                    className={`text-2xl transition-all duration-300 ${isActive('/orientation') ? 'opacity-100 text-[#4df0e3] [text-shadow:0_0_10px_#4df0e3]' : 'opacity-50 hover:opacity-100 hover:text-[#4df0e3] hover:[text-shadow:0_0_10px_#4df0e3]'}`}
                    title="Orientation"
                >
                    🎛️
                </Link>
                <Link
                    to="/settings"
                    className={`text-2xl transition-all duration-300 ${isActive('/settings') ? 'opacity-100 text-[#4df0e3] [text-shadow:0_0_10px_#4df0e3]' : 'opacity-50 hover:opacity-100 hover:text-[#4df0e3] hover:[text-shadow:0_0_10px_#4df0e3]'}`}
                    title="Settings"
                >
                    ⚙️
                </Link>
            </div>
            <div >

            </div>
        </nav>
    );
};