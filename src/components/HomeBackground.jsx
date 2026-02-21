import React from 'react';
import Spline from '@splinetool/react-spline';

export const HomeBackground = () => {
    return (
        <div className="absolute inset-0 z-0 overflow-hidden">
            {/* 'scale-110' or 'scale-125' zooms the 3D scene.
                'origin-center' ensures it zooms from the middle.
            */}
            <div className="w-full h-full transform scale-115 origin-center">
                <Spline scene="https://prod.spline.design/DV9e-ihg2jUKg8lb/scene.splinecode" />
            </div>

            {/* Subtle dark overlay for UI readability */}
            <div className="absolute inset-0 bg-black/20 pointer-events-none" />
        </div>
    );
};