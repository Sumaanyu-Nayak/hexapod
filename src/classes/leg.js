import * as THREE from "three";
import { config } from "../configuration";
import { sq, sqrt, createSphere, createCylinderAligned, createLine } from "./utils";

export class Leg extends EventTarget {
    constructor(id, origin, scene) {
        super();
        this.id = id;
        this.scene = scene;
        this.origin = origin;
        this.femurLength = config.hexapod.femur.length;
        this.tibiaLength = config.hexapod.tibia.length;

        this.localFramePosition = new THREE.Vector3();
        this.localFrameRotation = new THREE.Euler();

        this.FKMatrices = {
            T1: new THREE.Matrix4(),
            T2: new THREE.Matrix4(),
            T3: new THREE.Matrix4(),
            T1_rotated: new THREE.Matrix4(),
            T12: new THREE.Matrix4(),
            T123: new THREE.Matrix4(),
            baseRotation: new THREE.Matrix4(),
            reverseRotation: new THREE.Matrix4(),
        };

        this.createHierarchy();
    }

    createHierarchy() {
        this.localFrame = this.createLocalFrame();

        this.coxa = this.createCoxa();
        this.localFrame.add(this.coxa);

        this.femur = this.createFemur();
        this.coxa.add(this.femur);
        this.femur.position.set(config.hexapod.coxa.length, 0, 0);

        this.tibia = this.createTibia();
        this.femur.add(this.tibia);
        this.tibia.position.set(this.femurLength, 0, 0);

        this.scene.add(this.localFrame);
        this.localFrame.updateMatrixWorld(true);
    }

    saveLocalFramePose() {
        this.localFramePosition.copy(this.localFrame.position);
        this.localFrameRotation.copy(this.localFrame.rotation);
    }

    restoreLocalFramePose() {
        this.localFrame.position.copy(this.localFramePosition);
        this.localFrame.rotation.copy(this.localFrameRotation);
        this.localFrame.updateMatrixWorld(true);
    }

    createLocalFrame() {
        const frame = new THREE.Object3D();
        frame.position.set(this.origin.x, this.origin.y, this.origin.z);
        frame.rotateZ(this.id * (Math.PI / 3));
        frame.updateMatrixWorld();
        return frame;
    }

    createCoxa() {
        const sphere = createSphere({
            color: config.hexapod.coxa.color,
            radius: config.hexapod.coxa.radius,
        });
        sphere.scale.z = 1;
        return sphere;
    }

    createFemur() {
        const points = [
            new THREE.Vector3(0, 0, 0),
            new THREE.Vector3(this.femurLength, 0, 0),
        ];
        const mesh = createLine(points, config.hexapod.femur.color);
        const cylinder = createCylinderAligned({
            points: points,
            radiusTop: config.hexapod.femur.radiusTop,
            radiusBottom: config.hexapod.femur.radiusBottom,
            color: config.hexapod.femur.color,
        });
        mesh.add(cylinder);
        return mesh;
    }

    createTibia() {
        const points = [
            new THREE.Vector3(0, 0, 0),
            new THREE.Vector3(this.tibiaLength, 0, 0),
        ];
        let mesh = createLine(points, config.hexapod.tibia.color);
        const cylinder = createCylinderAligned({
            points: points,
            radiusTop: config.hexapod.tibia.radiusTop,
            radiusBottom: config.hexapod.tibia.radiusBottom,
            color: config.hexapod.tibia.color,
        });
        const sphere = createSphere({
            color: config.hexapod.colorKnee,
            radius: 0.06,
        });
        mesh.add(sphere);
        mesh.add(cylinder);
        return mesh;
    }

    updateLocalFrame(pose) {
        const euler = new THREE.Euler(pose.roll, pose.pitch, pose.yaw);
        const translation = new THREE.Vector3(pose.x, pose.y, pose.z);
        const origin = this.origin.clone();

        origin.add(translation);
        origin.applyEuler(euler);

        this.localFrame.position.set(origin.x, origin.y, origin.z);
        this.localFrame.updateMatrixWorld(true);
    }

    setJointAngles(pose, angles) {
        this.updateLocalFrame(pose);
        this.coxa.rotation.z = angles.gamma;
        this.femur.rotation.y = angles.beta;
        this.tibia.rotation.y = angles.alpha;
        this.localFrame.updateMatrixWorld(true);
    }

    calculateInverseKinematics(pose, targetPosition) {
        if (targetPosition.z < -0.1) {
            return false;
        }

        this.saveLocalFramePose();
        this.updateLocalFrame(pose);

        const localFrameWorldPosition = new THREE.Vector3(0, 0, 0);
        this.localFrame.getWorldPosition(localFrameWorldPosition);

        const targetLocal = targetPosition.clone();
        const rotationMatrix = new THREE.Matrix4();
        rotationMatrix.makeRotationZ(this.id * (Math.PI / 3));
        targetLocal.applyMatrix4(rotationMatrix);
        this.localFrame.worldToLocal(targetLocal);

        const F = this.femurLength;
        const T = this.tibiaLength;
        const FSquared = sq(F);
        const TSquared = sq(T);

        let x = targetLocal.x;
        let y = targetLocal.y;
        let z = targetPosition.z;

        const xzProjection = sqrt(sq(x) + sq(y)) - config.hexapod.coxa.length;
        const h = localFrameWorldPosition.z;
        const ACSquared = sq(h - z) + sq(xzProjection);
        const AC = sqrt(ACSquared);

        let alpha = Math.acos((TSquared + FSquared - ACSquared) / (2 * F * T));
        alpha = Math.PI - alpha;

        let beta1 = Math.acos((FSquared + ACSquared - TSquared) / (2 * F * AC));
        let beta2 = Math.atan2(xzProjection, h - z);
        let beta = beta1 + beta2;
        beta = Math.PI / 2 - beta;

        let gamma = Math.atan2(y, x);
        if (gamma > Math.PI / 2) gamma = NaN;
        if (gamma < -Math.PI / 2) gamma = NaN;

        this.restoreLocalFramePose();

        if (isNaN(alpha) || isNaN(beta) || isNaN(gamma)) {
            return false;
        }

        if (localFrameWorldPosition.z <= config.hexapod.coxa.radius) {
            return false;
        }

        return { alpha, beta, gamma };
    }

    calculateForwardKinematics(pose, angles) {
        const alpha = angles.alpha;
        const beta = angles.beta;
        const gamma = angles.gamma;

        this.saveLocalFramePose();
        this.updateLocalFrame(pose);

        const T1 = updateDHMatrix(this.FKMatrices.T1, {
            linkLength: 0,
            linkTwist: Math.PI / 2,
            linkOffset: 0,
            jointAngle: gamma,
        });

        const T2 = updateDHMatrix(this.FKMatrices.T2, {
            linkLength: this.femurLength,
            linkTwist: 0,
            linkOffset: 0,
            jointAngle: beta,
        });

        const T3 = updateDHMatrix(this.FKMatrices.T3, {
            linkLength: this.tibiaLength,
            linkTwist: 0,
            linkOffset: 0,
            jointAngle: alpha,
        });

        const baseRotation = this.FKMatrices.baseRotation;
        baseRotation.makeRotationZ(this.id * (Math.PI / 3));
        baseRotation.setPosition(this.localFrame.position.x, this.localFrame.position.y, 0);

        const T1_rotated = this.FKMatrices.T1_rotated.multiplyMatrices(baseRotation, T1);
        const T12 = this.FKMatrices.T12.multiplyMatrices(T1_rotated, T2);
        const T123 = this.FKMatrices.T123.multiplyMatrices(T12, T3);

        const origin = new THREE.Vector4(0, 0, 0, 1);
        const J3 = origin.clone().applyMatrix4(T123);

        const worldPosition = new THREE.Vector3(J3.x, J3.y, J3.z);
        this.localFrame.worldToLocal(worldPosition);

        const finalPosition = worldPosition.clone();
        const reverseRotation = this.FKMatrices.reverseRotation;
        reverseRotation.makeRotationZ(this.id * (-Math.PI / 3));

        this.localFrame.localToWorld(finalPosition);
        finalPosition.applyMatrix4(reverseRotation);
        finalPosition.z = -worldPosition.z;

        this.restoreLocalFramePose();

        return finalPosition;
    }
}

function updateDHMatrix(matrix, { linkLength, linkTwist, linkOffset, jointAngle }) {
    const cTheta = Math.cos(jointAngle);
    const sTheta = Math.sin(jointAngle);
    const cAlpha = Math.cos(linkTwist);
    const sAlpha = Math.sin(linkTwist);

    return matrix.set(
        cTheta, -sTheta * cAlpha, sTheta * sAlpha, linkLength * cTheta,
        sTheta, cTheta * cAlpha, -cTheta * sAlpha, linkLength * sTheta,
        0, sAlpha, cAlpha, linkOffset,
        0, 0, 0, 1
    );
}