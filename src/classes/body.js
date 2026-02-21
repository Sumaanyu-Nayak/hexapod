import * as THREE from 'three';
import { config } from '../configuration';
import { Events } from './common';
import { sampleCircle } from './utils';
import { Leg } from './leg';

export class Hexapod extends EventTarget {
    constructor(scene) {
        super();
        this.scene = scene;
        const coxaPoints = this.calculateCoxaPoints();
        this.legs = this.createLegs(coxaPoints);
        this.mesh = this.createMesh(coxaPoints);
        scene.add(this.mesh);
    }

    calculateCoxaPoints() {
        const points = sampleCircle({
            radius: config.hexapod.body.radius,
            interval: 60,
            offset: 0,
            z: config.hexapod.body.height,
        });

        const matrix = new THREE.Matrix4();
        matrix.makeScale(
            config.hexapod.coxa.scale.x,
            config.hexapod.coxa.scale.y,
            config.hexapod.coxa.scale.z,
        );

        return points.map((pt) => pt.applyMatrix4(matrix));
    }

    createExtrudeGeometry(points) {
        const shape = new THREE.Shape(points);
        const extrudeSettings = {
            depth: 0.1,
            bevelEnabled: true,
            curveSegments: 3,
            bevelSize: 0.1 * 2,
            bevelOffset: -0.15,
            bevelSegments: 32,
        };
        return new THREE.ExtrudeGeometry(shape, extrudeSettings);
    }

    createMesh(points) {
        const shapePoints = points.map(point => new THREE.Vector2(point.x, point.y));
        const material = new THREE.MeshPhysicalMaterial({
            iridescence: 1,
            color: config.hexapod.body.color,
        });

        const mesh = new THREE.Mesh(this.createExtrudeGeometry(shapePoints), material);
        mesh.scale.set(config.hexapod.body.scale.x, config.hexapod.body.scale.y, config.hexapod.body.scale.z);
        mesh.castShadow = config.shadows;
        mesh.receiveShadow = config.shadows;

        return mesh;
    }

    updateMesh() {
        const shapePoints = this.legs.map((leg) => {
            const position = new THREE.Vector3();
            leg.localFrame.getWorldPosition(position);
            return new THREE.Vector2(position.x, position.y);
        });

        this.mesh.geometry.dispose();
        this.mesh.geometry = this.createExtrudeGeometry(shapePoints);
    }

    createLegs(coxaPoints) {
        const legs = [];
        const legIndexes = [0, 1, 2, 3, 4, 5];

        legIndexes.forEach((legIndex) => {
            const leg = new Leg(legIndex, coxaPoints[legIndex], this.scene);
            legs.push(leg);
        });
        return legs;
    }

    setPose(pose) {
        this.updateMesh();
        this.mesh.position.z = pose.z;
        this.mesh.rotation.x = pose.roll;
        this.mesh.rotation.y = pose.pitch;
        this.mesh.updateMatrixWorld(true);

        this.dispatchEvent(new CustomEvent(Events.HexapodPoseUpdate, { detail: { pose } }));
    }

    updateBodyFK(pose, joints) {
        const endpoints = this.legs.map((leg, index) =>
            leg.calculateForwardKinematics(pose, joints[index])
        );

        let success = this.updateBodyIK(pose, endpoints);
        if (!success) return false;
        return endpoints;
    }

    updateBodyIK(pose, endpoints) {
        const joints = this.legs.map((leg, index) =>
            leg.calculateInverseKinematics(pose, endpoints[index])
        );

        const success = joints.every(angles => angles !== false);

        if (!success) return false;

        this.legs.map((leg, index) => {
            leg.setJointAngles(pose, joints[index]);
        });

        this.setPose(pose);

        this.dispatchEvent(new CustomEvent(Events.HexapodEndpointPositionsUpdate, { detail: { endpoints } }));
        this.dispatchEvent(new CustomEvent(Events.HexapodJointAnglesUpdate, { detail: { jointAngles: joints } }));

        return true;
    }
}