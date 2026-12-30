import { play } from './play.js';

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

export function centerOver(stage, form) {
    const formRect = form.getBoundingClientRect();
    const margin = 24;
    const highest = margin + stage.offsetHeight / 2;
    const lowest = window.innerHeight - margin - stage.offsetHeight / 2;
    const centerY = Math.max(highest, Math.min(formRect.top + formRect.height / 2, lowest));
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

export async function landOn(element, target) {
    play(target, { scale: [1, 0.965, 1.015, 1] }, { duration: 420, easing: 'ease-out' });
    await play(element, { opacity: [1, 0] }, { duration: 240, easing: 'ease-in' });
}
