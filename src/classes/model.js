import * as THREE from "three";
import { config } from "../configuration";

export class Model extends EventTarget {
    constructor() {
        super();
        this.selectedLegs = [];

        this.pose = {
            x: 0,
            y: 0,
            z: config.hexapod.body.height,
            roll: 0,
            pitch: 0,
            yaw: 0,
        };

        this.endpoints = [];
        this.joints = [];

        for (let i = 0; i < 6; i++) {
            this.endpoints.push(new THREE.Vector3(1, 0, 0));
            this.joints.push({ gamma: 0, beta: 0, alpha: 0 });
        }
    }

    setHexapod(hexapod) {
        this.hexapod = hexapod;
    }

    setAngles(id, angles) {
        this.joints[id].alpha = angles.alpha;
        this.joints[id].beta = angles.beta;
        this.joints[id].gamma = angles.gamma;
    }

    setEndpoint(id, endpoint) {
        this.endpoints[id].copy(endpoint);
    }

    setAttribute(attr, val) {
        this[attr] = val;
    }

    getAttribute(attr) {
        return this[attr];
    }

    setSelectedLegIndexes(value) {
        this.selectedLegs.length = 0;
        this.selectedLegs.push(...value);
    }

    getSelectedLegIndexes() {
        return this.selectedLegs;
    }

    setCategory(value) {
        this.category = value;
    }

    getCategory() {
        return this.category;
    }

    setEndpoints(endpoints) {
        endpoints.forEach((endpoint, index) => {
            this.endpoints[index].copy(endpoint);
        });
    }

    setJoints(joints) {
        joints.forEach((angles, index) => {
            this.joints[index].gamma = angles.gamma;
            this.joints[index].beta = angles.beta;
            this.joints[index].alpha = angles.alpha;
        });
    }
}