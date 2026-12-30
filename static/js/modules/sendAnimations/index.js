import { playLetterAnimation } from './letter.js';
import { playPopOutAnimation } from './popOut.js';
import { playPaperPlaneAnimation } from './paperPlane.js';
import { playDictionaryAnimation } from './dictionary.js';

const SEND_ANIMATIONS = [
    playLetterAnimation,
    playPopOutAnimation,
    playPaperPlaneAnimation,
    playDictionaryAnimation,
];

export async function playSendAnimation(form, fieldTexts, selectedPills) {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

    const playAnimation = pickRandom(SEND_ANIMATIONS);
    await playAnimation(form, fieldTexts, selectedPills);
}

function pickRandom(items) {
    return items[Math.floor(Math.random() * items.length)];
}
