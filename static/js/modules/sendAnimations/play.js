export function play(element, keyframes, options) {
    return element.animate(keyframes, { fill: 'both', ...options }).finished;
}
