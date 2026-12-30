import { playLetterAnimation } from './letter.js';

const SEND_ANIMATIONS = [
    playLetterAnimation,
];

export async function playSendAnimation(form, fieldTexts) {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

    const playAnimation = pickRandom(SEND_ANIMATIONS);
    await playAnimation(form, fieldTexts);
}

function pickRandom(items) {
    return items[Math.floor(Math.random() * items.length)];
}
