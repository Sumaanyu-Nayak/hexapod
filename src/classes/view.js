import { config } from "../configuration";
import { deg2rad } from "../utils";
import { Events } from "./common";

const sliderConfiguration = [
    { category: "body", parameter: "x", min: -0.5, max: 0.5, value: 0 },
    { category: "body", parameter: "y", min: -0.5, max: 0.5, value: 0 },
    { category: "body", parameter: "z", min: config?.hexapod?.body?.height || 0.4, max: 1, value: 0 },
    { category: "body", parameter: "roll", min: -deg2rad(35), max: deg2rad(35), value: 0 },
    { category: "body", parameter: "pitch", min: -deg2rad(35), max: deg2rad(35), value: 0 },
    { category: "body", parameter: "yaw", min: -deg2rad(45), max: deg2rad(45), value: 0 },
    { category: "joints", parameter: "gamma", min: -deg2rad(90), max: deg2rad(90), value: 0 },
    { category: "joints", parameter: "beta", min: -deg2rad(90), max: deg2rad(90), value: 0 },
    { category: "joints", parameter: "alpha", min: deg2rad(0), max: deg2rad(180), value: 0 },
    { category: "endpoints", parameter: "x", min: 0.6, max: 1.4, value: 1 },
    { category: "endpoints", parameter: "y", min: -0.5, max: 0.5, value: 0 },
    { category: "endpoints", parameter: "z", min: 0, max: 1.3, value: 0 },
];

export class View extends EventTarget {
    constructor() {
        super();
        this.setupTabbedView();
        this.sliderInputHandler = this.handleSliderInput.bind(this);
        this.setupSliders();
        this.setupButtons();
        this.lastSlider = null;
        this.EMA = new Map();
    }

    disableSliderInputHandler() {
        const target = document.getElementById("tab-group");
        if(target) target.removeEventListener("input", this.sliderInputHandler);
    }

    enableSliderInputHandler() {
        const target = document.getElementById("tab-group");
        if(target) target.addEventListener("input", this.sliderInputHandler);
    }

    setupTabbedView() {
        const tabbedView = new TabbedView();
        tabbedView.addEventListener(Events.TabSwitched, this.handleTabChange.bind(this));
        this.tabbedView = tabbedView;
    }

    setupSliders() {
        this.enableSliderInputHandler();

        sliderConfiguration.forEach((item) => {
            const slider = document.querySelector(
                `input[data-category=${item.category}][data-parameter=${item.parameter}]`
            );

            if (slider) {
                slider.min = String(item.min);
                slider.max = String(item.max);
                slider.value = String(0);
                slider.disabled = item.category === "joints" || item.category === "endpoints" ? true : false;
            }
        });
    }

    setupButtons() {
        const buttonsGrid = document.querySelectorAll(".button-grid");
        buttonsGrid.forEach((grid) => {
            grid.addEventListener("click", this.handleButtonClick.bind(this));
        });

        const resetButton = document.getElementById("reset-button");
        if (resetButton) {
            resetButton.style.opacity = '1';
            resetButton.addEventListener("click", () => {
                this.dispatchEvent(new CustomEvent(Events.ResetHexapod));
            });
            resetButton.addEventListener("touchstart", function () {
                resetButton.setAttribute("active", "active");
            });
            resetButton.addEventListener("touchend", function () {
                resetButton.removeAttribute("active");
            });
        }
    }

    setSliderValue(category, parameter, value) {
        const slider = document.querySelector(
            `input[data-category=${category}][data-parameter=${parameter}]`
        );
        if (slider) slider.value = value;

        const key = `${category}_${parameter}`;
        this.EMA.set(key, value);
    }

    enableSliders(category) {
        const sliders = document.querySelectorAll(`input[data-category=${category}]`);
        sliders.forEach((slider) => {
            slider.disabled = false;
        });
    }

    disableSliders(category) {
        const currentSelected = document.querySelector(".icon-button[selected]");
        currentSelected?.removeAttribute("selected");

        const sliders = document.querySelectorAll(`input[data-category=${category}]`);
        sliders.forEach((slider) => {
            slider.blur();
            slider.disabled = true;
        });
    }

    handleTabChange(event) {
        const detail = event.detail;
        event.stopImmediatePropagation();
        this.dispatchEvent(
            new CustomEvent(Events.TabSwitched, {
                detail: detail,
            })
        );
    }

    updateSlider() {
        const target = this.lastSlider;
        const category = target.dataset.category;
        const parameter = target.dataset.parameter;

        let value = Number(target.value);
        const key = `${category}_${parameter}`;

        if (this.EMA.has(key)) {
            let period = 5;
            let alpha = 2 / (period + 1);
            let EMA = this.EMA.get(key);
            EMA = alpha * value + (1 - alpha) * EMA;
            value = EMA;
            this.EMA.set(key, EMA);
        } else {
            this.EMA.set(key, Number(value));
        }

        this.dispatchEvent(
            new CustomEvent(Events.SliderInput, {
                detail: {
                    source: "user",
                    category: category,
                    parameter: parameter,
                    value: value,
                },
            })
        );

        this.lastSlider = null;
    }

    handleSliderInput(event) {
        const target = event.target;
        if (target.type !== "range") return;

        event.stopImmediatePropagation();

        if (this.lastSlider) return;

        this.lastSlider = target;
        requestAnimationFrame(this.updateSlider.bind(this));
    }

    handleButtonClick(event) {
        const target = event.target;

        if (!(target.dataset.category && target.dataset.legs)) {
            return;
        }

        event.stopImmediatePropagation();

        const currentSelected = document.querySelector(".icon-button[selected]");
        currentSelected?.removeAttribute("selected");
        target.setAttribute("selected", "selected");

        this.dispatchEvent(
            new CustomEvent(Events.LegSelectionChanged, {
                detail: {
                    value: JSON.parse(target.dataset.legs),
                    category: target.dataset.category,
                },
            })
        );
    }

    setTab(category) {
        if (this.tabbedView) {
            this.tabbedView.category = category;
        }
    }
}

class TabbedView extends EventTarget {
    constructor() {
        super();
        this.tabGroup = document.getElementById("tab-group");
        if(this.tabGroup) {
            this.tabs = this.tabGroup.children;
        }

        const tabButtonsContainer = document.getElementById("tab-buttons");
        if(tabButtonsContainer) {
            this.buttons = tabButtonsContainer.querySelectorAll(".tab-button");
        }

        this.previousTabIndex = -1;
        this.previousTabName = "null";
        this.currentTabIndex = -1;
        this.currentTabName = "null";

        this.registerEventListeners();
    }

    set category(value) {
        if(!this.buttons) return;
        if (value === "body") {
            this.buttons[0].click();
        } else if (value === "joints") {
            this.buttons[1].click();
        } else if (value === "endpoints") {
            this.buttons[2].click();
        } else if (value === "about") {
            this.buttons[3].click();
        }
    }

    registerEventListeners() {
        const tabButtons = document.getElementById("tab-buttons");
        if(tabButtons) {
            tabButtons.addEventListener("click", this.onClickTabButton.bind(this));
        }
    }

    onClickTabButton(event) {
        const target = event.target;
        const newIndex = Number(target.dataset.index);

        if (newIndex === this.currentTabIndex) return;

        const oldTab = this.tabs ? this.tabs[this.currentTabIndex] : null;
        const newTab = this.tabs ? this.tabs[newIndex] : null;
        const oldButton = this.buttons ? this.buttons[this.currentTabIndex] : null;
        const newButton = this.buttons ? this.buttons[newIndex] : null;

        if (!newTab) return;

        if (oldTab) {
            oldTab.style.opacity = "0";
        }

        if (oldButton) {
            oldButton.removeAttribute("selected");
            this.previousTabName = oldButton.innerText.toLowerCase();
        }

        if (newButton) {
            newButton.setAttribute("selected", "selected");
            this.currentTabName = newButton.innerText.toLowerCase();
        }

        newTab.scrollIntoView({ behavior: "smooth", block: "start" });
        newTab.style.opacity = "1";

        this.previousTabIndex = this.currentTabIndex;
        this.currentTabIndex = newIndex;

        this.dispatchEvent(
            new CustomEvent(Events.TabSwitched, {
                detail: {
                    value: this.currentTabName,
                },
            })
        );
    }
}