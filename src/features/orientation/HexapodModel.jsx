import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { useGLTF, Center } from '@react-three/drei';
import * as THREE from 'three';

export const HexapodModel = ({ orientationRef }) => {
    const pivotRef = useRef();
    const { scene } = useGLTF('/hexapod.glb');

    // Smoothness factor: 0.1 is very smooth/lazy, 0.5 is very responsive
    const lerpFactor = 0.2;

    useFrame(() => {
        if (pivotRef.current && orientationRef.current) {
            const { pitch, yaw, roll } = orientationRef.current;

            // Target rotations in Radians
            const targetX = THREE.MathUtils.degToRad(pitch);
            const targetY = THREE.MathUtils.degToRad(yaw);
            const targetZ = THREE.MathUtils.degToRad(-roll);

            // Butter-smooth interpolation (Lerping)
            pivotRef.current.rotation.x = THREE.MathUtils.lerp(pivotRef.current.rotation.x, targetX, lerpFactor);
            pivotRef.current.rotation.y = THREE.MathUtils.lerp(pivotRef.current.rotation.y, targetY, lerpFactor);
            pivotRef.current.rotation.z = THREE.MathUtils.lerp(pivotRef.current.rotation.z, targetZ, lerpFactor);
        }
    });

    return (
        <group position={[0, 0, 0]} rotation={[0, 0, 0]}>
            <group ref={pivotRef}>
                <Center>
                    <primitive object={scene} scale={0.8} />
                </Center>
            </group>
            <pointLight position={[0, 0, 0]} color="#06b6d4" intensity={3} distance={4} />
        </group>
    );
};

useGLTF.preload('/hexapod.glb');