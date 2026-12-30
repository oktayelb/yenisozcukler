import { play } from './play.js';
import { pointOnCurve } from './curve.js';

const FLIGHT_STEPS = 40;

export function createStage(className, markup, fieldTexts) {
    const stage = document.createElement('div');
    stage.className = `send-stage ${className}`;
    stage.setAttribute('aria-hidden', 'true');
    stage.innerHTML = markup;
    stage.querySelectorAll('[data-field]').forEach(line => {
        line.textContent = fieldTexts[line.dataset.field];
    });
    document.body.appendChild(stage);
    return stage;
}

export function centerOver(stage, form, spaceAbove = 0) {
    const formRect = form.getBoundingClientRect();
    const margin = 24;
    const highest = margin + spaceAbove + stage.offsetHeight / 2;
    const lowest = window.innerHeight - margin - stage.offsetHeight / 2;
    const centerY = Math.max(highest, Math.min(formRect.top + (formRect.height + spaceAbove) / 2, lowest));
    const centerX = formRect.left + formRect.width / 2;

    stage.style.left = `${centerX - stage.offsetWidth / 2}px`;
    stage.style.top = `${centerY - stage.offsetHeight / 2}px`;
}

export function offsetToField(line) {
    const field = document.getElementById(line.dataset.field);
    const fieldStyle = getComputedStyle(field);
    const fieldRect = field.getBoundingClientRect();
    const lineRect = line.getBoundingClientRect();
    const sameFontSize = parseFloat(fieldStyle.fontSize) / parseFloat(getComputedStyle(line).fontSize);

    return {
        x: fieldRect.left + parseFloat(fieldStyle.paddingLeft) - lineRect.left,
        y: fieldRect.top + parseFloat(fieldStyle.paddingTop) - lineRect.top,
        scale: Math.min(sameFontSize, fieldRect.width / lineRect.width),
    };
}

export async function flyOnto(element, target, { endScale, swing, duration }) {
    const from = element.getBoundingClientRect();
    const to = target.getBoundingClientRect();
    const endX = to.left + to.width / 2 - (from.left + from.width / 2);
    const endY = to.top + to.height / 2 - (from.top + from.height / 2);

    const keyframes = [];
    for (let step = 0; step <= FLIGHT_STEPS; step++) {
        const progress = step / FLIGHT_STEPS;
        const airborne = Math.sin(Math.PI * progress);
        const x = pointOnCurve(progress, swing, swing, endX);
        const y = pointOnCurve(progress, 40, endY * 0.95, endY);
        const scale = (1 + (endScale - 1) * progress) * (1 + 0.08 * airborne);
        const lean = Math.sign(swing) * 7 * Math.cos(Math.PI * progress) * airborne;

        keyframes.push({
            transform: `translate(${x}px, ${y}px) scale(${scale}) perspective(1000px)`
                + ` rotateX(${22 * airborne}deg) rotateZ(${lean}deg)`,
        });
    }
    await play(element, keyframes, { duration, easing: 'cubic-bezier(0.5, 0, 0.35, 1)' });
}

export async function landOn(element, target) {
    play(target, { scale: [1, 0.965, 1.015, 1] }, { duration: 420, easing: 'ease-out' });
    await play(element, { opacity: [1, 0] }, { duration: 240, easing: 'ease-in' });
}
