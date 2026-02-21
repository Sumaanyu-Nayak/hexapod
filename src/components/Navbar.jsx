import React from 'react';
import { NavLink } from 'react-router-dom';
import { Home, Map, Box, Settings } from 'lucide-react';

export const Navbar = () => {
    const navItems = [
        { path: '/', icon: <Home size={20} />, label: 'Home' },
        { path: '/map', icon: <Map size={20} />, label: 'Map' },
        { path: '/orientation', icon: <Box size={20} />, label: 'Orientation' },
        { path: '/settings', icon: <Settings size={20} />, label: 'Settings' },
    ];

    return (
        // Removed "fixed bottom-0" so it doesn't float over content
        <nav className="w-full bg-slate-900/95 border-t border-cyan-500/50 backdrop-blur-md">
            <div className="max-w-screen-xl mx-auto flex justify-around py-2 px-4">
                {navItems.map((item) => (
                    <NavLink key={item.path} to={item.path} className={({ isActive }) =>
                        `flex flex-col items-center p-1.5 rounded-lg transition-all duration-300 ${
                            isActive ? 'text-cyan-400 shadow-[0_0_10px_rgba(6,182,212,0.5)] bg-cyan-950/50' : 'text-slate-400 hover:text-cyan-200'
                        }`
                    }>
                        {item.icon}
                        <span className="text-[10px] mt-1 font-medium tracking-wide">{item.label}</span>
                    </NavLink>
                ))}
            </div>
        </nav>
    );
};