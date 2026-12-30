import { play } from './play.js';
import { pointOnCurve } from './curve.js';
import { createVoteControls } from '../voting.js';

const CARD_MARKUP = `
    <div class="pop-card-shadow"></div>
    <div class="pop-card-paper"></div>
    <div class="pop-card-content">
        <div class="pop-card-line pop-card-title"><span data-field="inputWord"></span></div>
        <div class="pop-card-line pop-card-etymology"><em>Köken:</em> <span data-field="inputEtymology"></span></div>
        <div class="pop-card-line pop-card-definition"><span data-field="inputDef"></span></div>
        <div class="pop-card-line pop-card-example"><span data-field="inputExample"></span></div>
        <div class="pop-card-line pop-card-tags"></div>
    </div>`;

const COPIED_FIELD_STYLES = [
    'paddingTop', 'paddingRight', 'paddingBottom', 'paddingLeft',
    'fontFamily', 'fontSize', 'fontWeight', 'lineHeight', 'letterSpacing', 'color',
];

const SMALLEST_CARD_WIDTH = 320;
const FLIGHT_STEPS = 40;

export async function playPopOutAnimation(form, fieldTexts, selectedPills) {
    const grid = form.closest('.form-card');
    const logo = document.querySelector('.logo-card');

    const layer = document.createElement('div');
    layer.className = 'pop-layer';
    layer.setAttribute('aria-hidden', 'true');
    document.body.appendChild(layer);

    const card = createCard(layer, grid, logo, fieldTexts, selectedPills);
    const pieces = [
        ...createWordPieces(layer, card, fieldTexts),
        ...createPillPieces(layer, card, selectedPills),
    ];

    form.classList.add('is-sending');
    selectedPills.forEach(pill => { pill.style.visibility = 'hidden'; });

    await pressGrid(grid);
    await popPieces(grid, pieces);
    await gatherPieces(card, pieces);

    form.classList.remove('is-sending');
    selectedPills.forEach(pill => { pill.style.visibility = ''; });

    showGrid(grid);
    await flyToLogo(card, logo);
    await landOnLogo(card, logo);
    layer.remove();
}

function createCard(layer, grid, logo, fieldTexts, selectedPills) {
    const card = document.createElement('div');
    card.className = 'pop-card';
    card.innerHTML = CARD_MARKUP;
    layer.appendChild(card);

    card.style.width = `${Math.max(logo.offsetWidth, SMALLEST_CARD_WIDTH)}px`;
    card.style.minHeight = `${logo.offsetHeight}px`;

    card.querySelectorAll('[data-field]').forEach(target => {
        addWords(target, fieldTexts[target.dataset.field]);
    });
    selectedPills.forEach(pill => {
        const tag = document.createElement('span');
        tag.className = 'pop-card-tag';
        tag.textContent = pill.textContent;
        card.querySelector('.pop-card-tags').appendChild(tag);
    });
    const votes = createVoteControls('word', { score: 0 });
    votes.classList.add('pop-card-votes');
    card.querySelector('.pop-card-content').appendChild(votes);
    shrinkTitleToFit(card.querySelector('.pop-card-title'));

    const gridRect = grid.getBoundingClientRect();
    const margin = 20;
    const highest = margin + card.offsetHeight / 2;
    const lowest = window.innerHeight - margin - card.offsetHeight / 2;
    const centerY = Math.max(highest, Math.min(gridRect.top + gridRect.height / 2, lowest));
    const centerX = gridRect.left + gridRect.width / 2;

    card.style.left = `${centerX - card.offsetWidth / 2}px`;
    card.style.top = `${centerY - card.offsetHeight / 2}px`;
    return card;
}

function addWords(container, text) {
    return text.split(/\s+/).map(word => {
        const span = document.createElement('span');
        span.className = 'pop-word';
        span.textContent = word;
        container.append(span, ' ');
        return span;
    });
}

function shrinkTitleToFit(title) {
    if (title.scrollWidth <= title.clientWidth) return;

    const fontSize = parseFloat(getComputedStyle(title).fontSize);
    title.style.fontSize = `${fontSize * title.clientWidth / title.scrollWidth}px`;
}

function createWordPieces(layer, card, fieldTexts) {
    const pieces = [];

    Object.entries(fieldTexts).forEach(([fieldId, text]) => {
        const field = document.getElementById(fieldId);
        const words = addWords(copyField(layer, field), text);
        const targets = card.querySelectorAll(`[data-field="${fieldId}"] .pop-word`);

        words.forEach((word, index) => {
            if (isInside(word, field)) {
                pieces.push(createPiece(word, targets[index]));
            } else {
                word.style.visibility = 'hidden';
            }
        });
    });
    return pieces;
}

function copyField(layer, field) {
    const copy = document.createElement('div');
    copy.className = 'pop-field';

    const fieldStyle = getComputedStyle(field);
    COPIED_FIELD_STYLES.forEach(name => { copy.style[name] = fieldStyle[name]; });
    copy.style.whiteSpace = field.tagName === 'INPUT' ? 'nowrap' : 'normal';

    placeOver(copy, field);
    layer.appendChild(copy);
    return copy;
}

function createPillPieces(layer, card, selectedPills) {
    const tags = card.querySelectorAll('.pop-card-tag');

    return selectedPills.map((pill, index) => {
        const copy = document.createElement('div');
        copy.className = 'category-pill selected pop-pill';
        copy.textContent = pill.textContent;
        placeOver(copy, pill);
        layer.appendChild(copy);
        return createPiece(copy, tags[index]);
    });
}

function placeOver(copy, original) {
    const rect = original.getBoundingClientRect();
    copy.style.left = `${rect.left}px`;
    copy.style.top = `${rect.top}px`;
    copy.style.width = `${rect.width}px`;
}

function createPiece(element, target) {
    const from = element.getBoundingClientRect();
    const to = target.getBoundingClientRect();

    return {
        element,
        x: to.left + to.width / 2 - (from.left + from.width / 2),
        y: to.top + to.height / 2 - (from.top + from.height / 2),
        scale: to.width / from.width,
        fitsOnCard: isInside(target, target.closest('.pop-card-line')),
    };
}

function isInside(element, container) {
    const rect = element.getBoundingClientRect();
    const containerRect = container.getBoundingClientRect();
    return rect.left < containerRect.right && rect.top + rect.height / 2 < containerRect.bottom;
}

async function pressGrid(grid) {
    await play(grid, { scale: [1, 0.965] }, { duration: 150, easing: 'cubic-bezier(0.5, 0, 0.9, 0.6)' });
}

async function popPieces(grid, pieces) {
    const gridDrops = play(grid, {
        scale: [0.965, 0.9],
        translate: ['0 0', '0 26px'],
        opacity: [1, 0],
    }, { duration: 340, easing: 'cubic-bezier(0.3, 0, 0.7, 1)' });

    const piecesPop = pieces.map(piece => {
        const tilt = (Math.random() - 0.5) * 7;
        return play(piece.element, {
            translate: ['0 0', '0 -16px', '0 -9px'],
            scale: [1, 1.14, 1],
            rotate: ['0deg', `${tilt}deg`, `${tilt / 2}deg`],
        }, { duration: 380, delay: Math.random() * 70, easing: 'cubic-bezier(0.2, 0.7, 0.3, 1)' });
    });

    await Promise.all([gridDrops, ...piecesPop]);
}

async function gatherPieces(card, pieces) {
    const content = card.querySelector('.pop-card-content');
    const stagger = Math.min(14, 220 / pieces.length);

    play(card, {
        opacity: [0, 1],
        scale: [0.86, 1],
    }, { duration: 420, delay: 180, easing: 'cubic-bezier(0.2, 0.8, 0.3, 1)' });

    await Promise.all(pieces.map((piece, index) => play(piece.element, {
        translate: `${piece.x}px ${piece.y}px`,
        scale: piece.scale,
        rotate: '0deg',
        opacity: piece.fitsOnCard ? 1 : 0,
    }, { duration: 520, delay: index * stagger, easing: 'cubic-bezier(0.5, 0, 0.15, 1)' })));

    const contentAppears = play(content, { opacity: [0, 1] }, { duration: 150 });
    const piecesFade = pieces.map(piece => play(piece.element, { opacity: 0 }, { duration: 150 }));
    await Promise.all([contentAppears, ...piecesFade]);
}

function showGrid(grid) {
    grid.getAnimations().forEach(animation => animation.cancel());
    play(grid, {
        opacity: [0, 1],
        scale: [0.97, 1],
    }, { fill: 'none', duration: 520, easing: 'cubic-bezier(0.2, 0.8, 0.3, 1)' });
}

async function flyToLogo(card, logo) {
    play(card.querySelector('.pop-card-shadow'), {
        opacity: [0.4, 1, 0.2],
        translate: ['0 0', '0 34px', '0 0'],
    }, { duration: 820, easing: 'ease-in-out' });

    await play(card, flightKeyframes(card, logo), {
        duration: 820,
        easing: 'cubic-bezier(0.5, 0, 0.35, 1)',
    });
}

function flightKeyframes(card, logo) {
    const cardRect = card.getBoundingClientRect();
    const logoRect = logo.getBoundingClientRect();
    const endX = logoRect.left + logoRect.width / 2 - (cardRect.left + cardRect.width / 2);
    const endY = logoRect.top + logoRect.height / 2 - (cardRect.top + cardRect.height / 2);
    const endScale = logoRect.width / cardRect.width;
    const swing = Math.min(150, window.innerWidth * 0.12);

    const keyframes = [];
    for (let step = 0; step <= FLIGHT_STEPS; step++) {
        const progress = step / FLIGHT_STEPS;
        const x = pointOnCurve(progress, -swing, -swing, endX);
        const y = pointOnCurve(progress, 40, endY * 0.95, endY);
        const airborne = Math.sin(Math.PI * progress);
        const scale = (1 + (endScale - 1) * progress) * (1 + 0.08 * airborne);
        const lean = -6 * Math.cos(Math.PI * progress) * airborne;

        keyframes.push({
            transform: `translate(${x}px, ${y}px) scale(${scale}) perspective(1000px)`
                + ` rotateX(${22 * airborne}deg) rotateZ(${lean}deg)`,
        });
    }
    return keyframes;
}

async function landOnLogo(card, logo) {
    play(logo, { scale: [1, 0.965, 1.015, 1] }, { duration: 420, easing: 'ease-out' });

    await play(card, {
        opacity: [1, 0],
        scale: [1, 0.965],
    }, { duration: 260, easing: 'ease-in' });
}
