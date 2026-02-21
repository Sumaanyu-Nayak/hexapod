import * as THREE from 'three';
import { deg2rad, rad2deg, sampleCircle, sq, sqrt, createCylinderAligned, createLine, assert } from '../utils';
import { Hexapod } from './body';
import { EndpointInterpolator, Animator, Bezier, Eazier, Animation } from './animation';
import { Events } from './common';
import { View } from './view';
import { Model } from './model';

export class HexapodController {
    constructor(scene) {
        this.hexapod = new Hexapod(scene);
        this.model = new Model();
        this.view = new View();

        this.addViewEventListeners();
        this.addHexapodEventListeners();

        this.view.setTab('body');
        this.hexapod.updateBodyIK(this.model.pose, this.model.endpoints);

        const animator = new Animator(this.hexapod, this.model);
        this.animator = animator;

        setTimeout(this.queueIntroAnimation.bind(this), 750);
    }

    queueIntroAnimation() {
        this.disableAllSliders();
        this.hexapodStand().then(() =>
            this.hexapodWiggle.bind(this, 10)().then(this.enableSliders.bind(this, "body"))
        );
    }

    hexapodStand() {
        return this.animator.queueAnimation(
            new Animation({
                z: Eazier([0.17, 0.4, 1, 0.3], 8),
            })
                .setDuration(0.8)
                .setEasing('ease-out')
        );
    }

    hexapodWiggle(angle = 10) {
        const tilt = deg2rad(angle);
        const pose = this.model.pose;

        this.animator.queueAnimation(
            new Animation({
                x: [pose.x, 0],
                y: [pose.y, 0],
                z: [pose.z, 0.3],
                roll: [pose.roll, 0],
                pitch: [pose.pitch, 0],
                yaw: [pose.yaw, 0],
            }).setDuration(0.1)
        );

        return this.animator.queueAnimation(
            new Animation({
                z: [0.3, 0.6, 0.3, 0.4],
                roll: [
                    0, tilt, tilt, 0, -tilt, -tilt, -tilt, 0, tilt, tilt,
                    tilt, 0, -tilt, -tilt, -tilt, 0, tilt, tilt,
                    tilt, 0, -tilt, -tilt, -tilt, 0, tilt, tilt, 0,
                ],
                pitch: [
                    0, 0, tilt, tilt, tilt, 0, -tilt, -tilt, -tilt, 0,
                    tilt, tilt, tilt, 0, -tilt, -tilt, -tilt, 0,
                    tilt, tilt, tilt, 0, -tilt, -tilt, -tilt, 0, 0,
                ],
            })
                .setDirection('normal')
                .setDuration(2.5)
                .setEasing('ease-in-out')
        );
    }

    addViewEventListeners() {
        this.view.addEventListener(Events.TabSwitched, (event) => {
            const detail = event.detail;
            let category = this.model.getCategory();

            if (category === 'joints' || category === 'endpoints') {
                this.view.disableSliders(category);
            }

            let newCategory = detail.value;
            this.model.setCategory(newCategory);

            if (newCategory === 'joints' || newCategory === 'endpoints') {
                this.view.disableSliders(newCategory);
            }
        });

        this.view.addEventListener(Events.LegSelectionChanged, (event) => {
            const detail = event.detail;
            this.model.setSelectedLegIndexes(detail.value);

            let category = this.model.getCategory();

            if (category === 'joints') {
                const { gamma, beta, alpha } = this.model.joints[this.model.getSelectedLegIndexes()[0]];
                this.view.setSliderValue(category, 'gamma', String(gamma));
                this.view.setSliderValue(category, 'beta', String(beta));
                this.view.setSliderValue(category, 'alpha', String(alpha));
            } else if (category === 'endpoints') {
                const { x, y, z } = this.model.endpoints[this.model.getSelectedLegIndexes()[0]];
                this.view.setSliderValue(category, 'x', String(x));
                this.view.setSliderValue(category, 'y', String(y));
                this.view.setSliderValue(category, 'z', String(z));
            }
            this.view.enableSliders(this.model.getCategory());
        });

        this.view.addEventListener(Events.SliderInput, this.handleSliderInput.bind(this));
        this.view.addEventListener(Events.ResetHexapod, this.resetHexapod.bind(this));
    }

    addHexapodEventListeners() {
        this.hexapod.addEventListener(Events.HexapodPoseUpdate, (event) => {
            const detail = event.detail;
            const pose = detail.pose;

            this.model.pose.x = pose.x;
            this.model.pose.y = pose.y;
            this.model.pose.z = pose.z;
            this.model.pose.roll = pose.roll;
            this.model.pose.pitch = pose.pitch;
            this.model.pose.yaw = pose.yaw;

            this.view.setSliderValue('body', 'x', pose.x);
            this.view.setSliderValue('body', 'y', pose.y);
            this.view.setSliderValue('body', 'z', pose.z);
            this.view.setSliderValue('body', 'roll', pose.roll);
            this.view.setSliderValue('body', 'pitch', pose.pitch);
            this.view.setSliderValue('body', 'yaw', pose.yaw);
        });

        this.hexapod.addEventListener(Events.HexapodJointAnglesUpdate, (event) => {
            const detail = event.detail;
            const jointAngles = detail.jointAngles;

            this.model.setJoints(jointAngles);
            let indexes = this.model.getSelectedLegIndexes();

            if (indexes.length > 0) {
                let index = indexes[0];
                const legJointAngles = this.model.joints[index];

                this.view.setSliderValue('joints', 'gamma', String(legJointAngles.gamma));
                this.view.setSliderValue('joints', 'beta', String(legJointAngles.beta));
                this.view.setSliderValue('joints', 'alpha', String(legJointAngles.alpha));
            }
        });

        this.hexapod.addEventListener(Events.HexapodEndpointPositionsUpdate, (event) => {
            const detail = event.detail;
            const endpoints = detail.endpoints;
            this.model.setEndpoints(endpoints);

            let indexes = this.model.getSelectedLegIndexes();

            if (indexes.length > 0) {
                let index = indexes[0];
                const endpoint = this.model.endpoints[index];

                this.view.setSliderValue('endpoints', 'x', String(endpoint.x));
                this.view.setSliderValue('endpoints', 'y', String(endpoint.y));
                this.view.setSliderValue('endpoints', 'z', String(endpoint.z));
            }
        });

        this.hexapod.addEventListener(Events.HexapodAnimationStarted, this.disableAllSliders.bind(this));
        this.hexapod.addEventListener(Events.HexapodAnimationFinished, this.enableAllSliders.bind(this));
        this.hexapod.addEventListener(Events.HexapodAnimationStopped, this.enableAllSliders.bind(this));
    }

    disableAllSliders() {
        this.view.disableSliders('body');
        this.view.disableSliders('joints');
        this.view.disableSliders('endpoints');
    }

    disableSliders(...sliders) {
        const target = sliders;
        const categories = ['body', 'joints', 'endpoints'];

        target.forEach((category) => {
            if (categories.includes(category)) {
                this.view.disableSliders(category);
            }
        });
    }

    enableAllSliders() {
        this.view.enableSliders('body');
        this.view.enableSliders('joints');
        this.view.enableSliders('endpoints');
    }

    enableSliders(...sliders) {
        const target = sliders;
        const categories = ['body', 'joints', 'endpoints'];

        target.forEach((category) => {
            if (categories.includes(category)) {
                this.view.enableSliders(category);
            }
        });
    }

    animate() {
        this.animator.step();
    }

    handleSliderInput(event) {
        const detail = event.detail;
        this.view.disableSliderInputHandler();

        const source = detail.source;
        const category = detail.category;
        const parameter = detail.parameter;
        const value = detail.value;

        if (category === 'body') {
            this.updateBody(source, category, parameter, value);
        } else if (category === 'joints') {
            this.updateJoint(source, category, parameter, value);
        } else if (category === 'endpoints') {
            this.updateEndpoint(source, category, parameter, value);
        }

        this.view.enableSliderInputHandler();
    }

    updateBody(source, category, parameter, value) {
        const oldPose = this.model.pose;
        const endpoints = this.model.endpoints;

        const newPose = {
            x: oldPose.x,
            y: oldPose.y,
            z: oldPose.z,
            roll: oldPose.roll,
            pitch: oldPose.pitch,
            yaw: oldPose.yaw,
        };

        newPose[parameter] = value;
        const success = this.hexapod.updateBodyIK(newPose, endpoints);

        if (success) {
            this.model.pose = newPose;
        } else {
            console.log('Body IK failure!');
            this.view.setSliderValue(category, parameter, oldPose[parameter]);
        }
    }

    updateJoint(source, category, parameter, value) {
        const pose = this.model.pose;
        const oldJointAngles = this.model.joints;
        const newJointAngles = oldJointAngles.map((obj) => ({ ...obj }));
        const indexes = this.model.getSelectedLegIndexes();

        for (let i = 0; i < 6; i++) {
            if (indexes.includes(i)) {
                newJointAngles[i][parameter] = value;
            }
        }

        const result = this.hexapod.updateBodyFK(pose, newJointAngles);
        if (!result) {
            this.view.setSliderValue(category, parameter, oldJointAngles[indexes[0]][parameter]);
        }
    }

    updateEndpoint(source, category, parameter, value) {
        const pose = this.model.pose;
        const oldEndpoints = this.model.endpoints;
        const newEndpoints = this.model.endpoints.map((endPoint) => endPoint.clone());
        const indexes = this.model.getSelectedLegIndexes();

        for (let i = 0; i < 6; i++) {
            if (indexes.includes(i)) {
                newEndpoints[i][parameter] = value;
            }
        }

        const result = this.hexapod.updateBodyIK(pose, newEndpoints);
        if (!result) {
            this.view.setSliderValue(category, parameter, oldEndpoints[indexes[0]][parameter]);
        }
    }

    resetHexapod() {
        const pose = this.model.pose;
        const endpointsFrom = this.model.endpoints;
        const endpointsTo = [];
        for (let i = 0; i < 6; i++) {
            endpointsTo.push(new THREE.Vector3(1, 0, 0));
        }

        this.animator.queueAnimation(
            new Animation({
                x: [pose.x, 0],
                y: [pose.y, 0],
                z: [pose.z, 0.4],
                roll: [this.model.pose.roll, 0],
                pitch: [pose.pitch, 0],
                yaw: [pose.yaw, 0],
                endpoints: [endpointsFrom, endpointsTo]
            }).setEasing("ease-out").setDuration(0.5)
        );
    }
}