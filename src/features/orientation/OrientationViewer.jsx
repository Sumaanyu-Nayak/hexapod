import React from 'react';
import { Canvas } from '@react-three/fiber';
import { OrbitControls, Grid } from '@react-three/drei';
import { HexapodModel } from './HexapodModel';

export const OrientationViewer = ({ orientationRef }) => (
    <div className="w-full h-full rounded-xl overflow-hidden bg-slate-950 border border-cyan-500/30">
        <Canvas camera={{ position: [5, 5, 5], fov: 45 }}>
            <ambientLight intensity={0.7} />
            <directionalLight position={[10, 10, 5]} intensity={1.5} />
            <HexapodModel orientationRef={orientationRef} />
            <Grid position={[0, -2, 0]} infiniteGrid fadeDistance={20} cellColor="#06b6d4" sectionColor="#0284c7" />
            <OrbitControls enablePan={false} />
        </Canvas>
    </div>
);