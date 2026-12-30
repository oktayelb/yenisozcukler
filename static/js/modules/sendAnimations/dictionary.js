import { play } from './play.js';
import { createStage, centerOver, offsetToField, flyOnto, landOn } from './stage.js';

const OTHER_ENTRY = '<div class="book-entry"><i></i><i></i><i></i></div>';
const PLAIN_PAGE = `<div class="book-page">${OTHER_ENTRY.repeat(6)}</div>`;

const BOOK_MARKUP = `
    <div class="book-fade"><div class="book">
        <div class="book-back-cover"></div>
        <div class="book-page book-target-page">
            <div class="book-initial"></div>
            ${OTHER_ENTRY.repeat(2)}
            <div class="book-gap"></div>
            <div class="book-later-entries">${OTHER_ENTRY.repeat(3)}</div>
        </div>
        <div class="book-leaf"><div class="book-leaf-front">${PLAIN_PAGE}</div><div class="book-leaf-back">${PLAIN_PAGE}</div></div>
        <div class="book-leaf"><div class="book-leaf-front">${PLAIN_PAGE}</div><div class="book-leaf-back">${PLAIN_PAGE}</div></div>
        <div class="book-leaf"><div class="book-leaf-front">${PLAIN_PAGE}</div><div class="book-leaf-back">${PLAIN_PAGE}</div></div>
        <div class="book-leaf book-cover">
            <div class="book-leaf-front"><span>Yeni<br>Sözcükler</span></div>
            <div class="book-leaf-back"></div>
        </div>
    </div></div>
    <div class="book-new-entry">
        <div class="book-slip"></div>
        <div class="book-line book-word" data-field="inputWord"></div>
        <div class="book-line book-etymology" data-field="inputEtymology"></div>
        <div class="book-line book-definition" data-field="inputDef"></div>
        <div class="book-line book-example" data-field="inputExample"></div>
        <div class="book-underline"></div>
    </div>`;

const WIDTH_IN_EM = 32;
const SLIP_GAP_EM = 2;

export async function playDictionaryAnimation(form, fieldTexts) {
    const logo = document.querySelector('.logo-card');
    const stage = createStage('dictionary', BOOK_MARKUP, fieldTexts);
    stage.style.fontSize = `${Math.min(16, (window.innerWidth - 24) / WIDTH_IN_EM)}px`;
    stage.querySelector('.book-initial').textContent = fieldTexts.inputWord[0].toLocaleUpperCase('tr');
    const hover = prepareEntry(stage, form);

    form.classList.add('is-sending', 'is-dimmed');
    await Promise.all([gatherSlip(stage), bringBook(stage)]);
    await openBook(stage);
    await placeEntry(stage, hover);
    await closeBook(stage);
    form.classList.remove('is-sending', 'is-dimmed');
    await flyOnto(stage, logo, {
        endScale: logo.offsetHeight * 0.92 / stage.offsetHeight,
        swing: Math.min(150, window.innerWidth * 0.12),
        duration: 860,
    });
    await landOn(stage, logo);
    stage.remove();
}

function prepareEntry(stage, form) {
    const entry = stage.querySelector('.book-new-entry');
    const gap = stage.querySelector('.book-gap');
    const em = parseFloat(stage.style.fontSize);
    const spaceAboveBook = entry.offsetHeight + SLIP_GAP_EM * em;

    gap.style.height = `${entry.offsetHeight}px`;
    entry.style.top = `${gap.offsetTop}px`;
    stage.querySelector('.book-later-entries').style.transform = `translateY(${-entry.offsetHeight}px)`;
    centerOver(stage, form, spaceAboveBook);

    const hover = `${-7.5 * em}px ${-(gap.offsetTop + spaceAboveBook)}px`;
    entry.style.translate = hover;
    return hover;
}

async function gatherSlip(stage) {
    const lines = Array.from(stage.querySelectorAll('.book-line'));

    play(stage.querySelector('.book-slip'), { opacity: [0, 1] }, { duration: 360, delay: 160 });
    await Promise.all(lines.map((line, index) => {
        const { x, y, scale } = offsetToField(line);
        return play(line, {
            transform: [`translate(${x}px, ${y}px) scale(${scale})`, 'none'],
        }, { duration: 580, delay: index * 45, easing: 'cubic-bezier(0.45, 0, 0.15, 1)' });
    }));
}

async function bringBook(stage) {
    play(stage.querySelector('.book-fade'), { opacity: [0, 1] }, { duration: 260, delay: 160 });
    await play(stage.querySelector('.book'), {
        transform: [
            'translate(-7.5em, 5em) rotateX(38deg)',
            'translate(-7.5em, 0em) rotateX(0deg)',
        ],
    }, { duration: 520, delay: 160, easing: 'cubic-bezier(0.2, 0.7, 0.3, 1)' });
}

async function openBook(stage) {
    const leaves = Array.from(stage.querySelectorAll('.book-leaf')).reverse();

    play(stage.querySelector('.book'), {
        transform: ['translate(-7.5em, 0em)', 'translate(0em, 0em)'],
    }, { duration: 560, easing: 'cubic-bezier(0.45, 0, 0.2, 1)' });

    await Promise.all(leaves.map((leaf, index) => turnLeaf(leaf, leaves.length - index, [0, -180], {
        duration: 540,
        delay: index * 110,
        easing: 'cubic-bezier(0.45, 0, 0.3, 1)',
    })));
}

function turnLeaf(leaf, height, angles, timing) {
    return play(leaf, {
        transform: angles.map(angle => `rotateY(${angle}deg) translateZ(${height}px)`),
    }, timing);
}

async function placeEntry(stage, hover) {
    const entry = stage.querySelector('.book-new-entry');
    const gap = stage.querySelector('.book-gap');

    const entriesMove = play(stage.querySelector('.book-later-entries'), {
        transform: [`translateY(${-gap.offsetHeight}px)`, 'translateY(0px)'],
    }, { duration: 420, easing: 'cubic-bezier(0.4, 0, 0.2, 1)' });

    const entryDrops = play(entry, {
        translate: [hover, '0px 0px'],
        rotate: ['0deg', '-3deg', '0deg'],
        scale: [1, 1.1, 1],
    }, { duration: 560, delay: 120, easing: 'cubic-bezier(0.5, 0, 0.2, 1)' });
    play(stage.querySelector('.book-slip'), { opacity: [1, 0] }, { duration: 200, delay: 560 });

    await Promise.all([entriesMove, entryDrops]);
    await play(stage.querySelector('.book-underline'), { scale: ['0 1', '1 1'] }, { duration: 260, easing: 'ease-out' });

    gap.appendChild(entry);
    entry.classList.add('is-printed');
}

async function closeBook(stage) {
    const leaves = Array.from(stage.querySelectorAll('.book-leaf'));

    play(stage.querySelector('.book'), {
        transform: ['translate(0em, 0em)', 'translate(-7.5em, 0em)'],
    }, { duration: 620, delay: 260, easing: 'cubic-bezier(0.45, 0, 0.2, 1)' });

    await Promise.all(leaves.map((leaf, index) => turnLeaf(leaf, index + 1, [-180, 0], {
        duration: 560,
        delay: 240 + index * 45,
        easing: 'cubic-bezier(0.5, 0, 0.3, 1)',
    })));
}
