import { play } from './play.js';
import { createStage, centerOver, offsetToField, landOn } from './stage.js';

const PLANE_MARKUP = `
    <svg class="plane-trail">
        <defs>
            <mask id="planeTrailMask" maskUnits="userSpaceOnUse">
                <path class="plane-trail-mask plane-trail-path" pathLength="1"/>
            </mask>
        </defs>
        <g mask="url(#planeTrailMask)"><path class="plane-trail-dots plane-trail-path"/></g>
    </svg>
    <div class="plane-shadow"><div class="plane-shadow-blur"></div></div>
    <div class="plane-sheet">
        <div class="plane-sheet-shadow"></div>
        <div class="plane-face plane-body"><div class="plane-corner-cover"></div></div>
        <div class="plane-face plane-side-left"><div class="plane-corner-cover"></div></div>
        <div class="plane-face plane-side-right"><div class="plane-corner-cover"></div></div>
        <div class="plane-face plane-corner-left"></div>
        <div class="plane-face plane-corner-right"></div>
        <div class="plane-text">
            <div class="plane-line plane-word" data-field="inputWord"></div>
            <div class="plane-line plane-etymology" data-field="inputEtymology"></div>
            <div class="plane-line plane-definition" data-field="inputDef"></div>
            <div class="plane-line plane-example" data-field="inputExample"></div>
        </div>
    </div>
    <div class="plane-model">
        <div class="plane-hinge plane-keel plane-keel-left">
            <div class="plane-face plane-keel-face"></div>
            <div class="plane-hinge plane-wing plane-wing-left"><div class="plane-face plane-wing-face"></div></div>
        </div>
        <div class="plane-hinge plane-keel plane-keel-right">
            <div class="plane-face plane-keel-face"></div>
            <div class="plane-hinge plane-wing plane-wing-right"><div class="plane-face plane-wing-face"></div></div>
        </div>
    </div>`;

const FLIGHT_STEPS = 90;
const FLIGHT_TIMING = { duration: 1900, easing: 'cubic-bezier(0.4, 0.05, 0.6, 0.95)' };

export async function playPaperPlaneAnimation(form, fieldTexts) {
    const logo = document.querySelector('.logo-card');
    const stage = createStage('plane', PLANE_MARKUP, fieldTexts);
    centerOver(stage, form);

    form.classList.add('is-sending', 'is-dimmed');
    await writeSheet(stage);
    printTextOnFaces(stage);
    await foldCorners(stage);
    await foldSides(stage);
    await openWings(stage);
    form.classList.remove('is-sending', 'is-dimmed');
    await flyPlane(stage, logo);
    await landOn(stage, logo);
    stage.remove();
}

async function writeSheet(stage) {
    const sheetParts = stage.querySelectorAll('.plane-sheet-shadow, .plane-sheet > .plane-face');
    const lines = Array.from(stage.querySelectorAll('.plane-line'));

    sheetParts.forEach(part => play(part, { opacity: [0, 1] }, { duration: 320 }));

    await Promise.all(lines.map((line, index) => {
        const { x, y, scale } = offsetToField(line);
        return play(line, {
            transform: [`translate(${x}px, ${y}px) scale(${scale})`, 'none'],
        }, { duration: 600, delay: index * 50, easing: 'cubic-bezier(0.45, 0, 0.15, 1)' });
    }));
}

function printTextOnFaces(stage) {
    const text = stage.querySelector('.plane-text');
    stage.querySelectorAll('.plane-body, .plane-side-left, .plane-side-right').forEach(face => {
        face.prepend(text.cloneNode(true));
    });
    text.remove();
}

async function foldCorners(stage) {
    const timing = { duration: 380, easing: 'cubic-bezier(0.5, 0, 0.3, 1)' };

    play(stage.querySelector('.plane-sheet-shadow'), { opacity: [1, 0] }, { duration: 380 });
    play(stage.querySelector('.plane-shadow'), { opacity: [0, 0.6] }, { duration: 380 });
    await Promise.all([
        fold(stage.querySelector('.plane-corner-left'), 'rotate3d(-1, 1, 0,', 180, { ...timing, delay: 120 }),
        fold(stage.querySelector('.plane-corner-right'), 'rotate3d(1, 1, 0,', -180, { ...timing, delay: 220 }),
    ]);

    stage.querySelectorAll('.plane-corner-cover').forEach(cover => { cover.style.visibility = 'visible'; });
    stage.querySelectorAll('.plane-corner-left, .plane-corner-right').forEach(corner => corner.remove());
}

async function foldSides(stage) {
    const timing = { duration: 420, easing: 'cubic-bezier(0.5, 0, 0.3, 1)' };
    const left = stage.querySelector('.plane-side-left');
    const right = stage.querySelector('.plane-side-right');

    hidePrintHalfway(left, { ...timing });
    hidePrintHalfway(right, { ...timing, delay: 110 });
    await Promise.all([
        fold(left, 'rotate3d(-0.4142, 1, 0,', 180, { ...timing }),
        fold(right, 'rotate3d(0.4142, 1, 0,', -180, { ...timing, delay: 110 }),
    ]);
}

function fold(element, rotation, angle, timing) {
    return play(element, {
        transform: [`perspective(900px) ${rotation} 0deg)`, `perspective(900px) ${rotation} ${angle}deg)`],
        filter: ['brightness(1)', 'brightness(0.8)', 'brightness(0.95)'],
    }, timing);
}

function hidePrintHalfway(face, timing) {
    Array.from(face.children).forEach(child => {
        play(child, { opacity: [1, 1, 0, 0], offset: [0, 0.5, 0.5, 1] }, timing);
    });
}

async function openWings(stage) {
    stage.querySelector('.plane-sheet').remove();
    stage.querySelector('.plane-model').style.visibility = 'visible';

    const timing = { duration: 360, easing: 'cubic-bezier(0.4, 0, 0.2, 1)' };
    await Promise.all([
        play(stage.querySelector('.plane-shadow'), { opacity: [0.6, 1] }, timing),
        play(stage.querySelector('.plane-keel-left'), { transform: ['rotateY(0deg)', 'rotateY(76deg)'] }, timing),
        play(stage.querySelector('.plane-keel-right'), { transform: ['rotateY(0deg)', 'rotateY(-76deg)'] }, timing),
        play(stage.querySelector('.plane-wing-left'), { transform: ['rotateY(0deg)', 'rotateY(-66deg)'] }, timing),
        play(stage.querySelector('.plane-wing-right'), { transform: ['rotateY(0deg)', 'rotateY(66deg)'] }, timing),
    ]);
}

async function flyPlane(stage, logo) {
    const path = drawTrail(stage, logo);
    const { planeKeyframes, shadowKeyframes } = flightKeyframes(stage, path);

    play(stage.querySelector('.plane-trail-mask'), { strokeDashoffset: [1.04, 0.04] }, FLIGHT_TIMING);
    play(stage.querySelector('.plane-shadow'), shadowKeyframes, FLIGHT_TIMING);
    await play(stage.querySelector('.plane-model'), planeKeyframes, FLIGHT_TIMING);
}

function drawTrail(stage, logo) {
    const stageRect = stage.getBoundingClientRect();
    const logoRect = logo.getBoundingClientRect();
    const startX = stageRect.left + stageRect.width / 2;
    const startY = stageRect.top + stageRect.height * 0.55;
    const endX = logoRect.left + logoRect.width / 2 - startX;
    const endY = logoRect.top + logoRect.height / 2 - startY;
    const width = Math.min(400, window.innerWidth * 0.32);

    const curve = `M 0 0 C 0 -150 ${width} -190 ${width} -30`
        + ` C ${width} 110 ${width * 0.2} 130 ${-width * 0.55} 40`
        + ` C ${-width * 1.05} -20 ${-width * 0.95} ${endY * 0.92} ${endX} ${endY}`;

    const paths = stage.querySelectorAll('.plane-trail-path');
    paths.forEach(path => {
        path.setAttribute('d', curve);
        path.setAttribute('transform', `translate(${startX} ${startY})`);
    });
    return paths[1];
}

function flightKeyframes(stage, path) {
    const length = path.getTotalLength();
    const planeKeyframes = [];
    const shadowKeyframes = [];
    let previousHeading = 0;

    for (let step = 0; step <= FLIGHT_STEPS; step++) {
        const progress = step / FLIGHT_STEPS;
        const point = path.getPointAtLength(progress * length);
        const pitch = 32 * Math.min(1, progress * 7);
        const heading = headingAt(path, progress * length, pitch, previousHeading);
        const bank = Math.max(-34, Math.min(34, (heading - previousHeading) * 5));
        const scale = 1 - 0.78 * progress;
        previousHeading = heading;

        planeKeyframes.push({
            transform: `translate(${point.x}px, ${point.y}px) scale(${scale}) perspective(900px)`
                + ` rotateX(${pitch}deg) rotateZ(${heading}deg) rotateY(${bank}deg)`,
        });
        shadowKeyframes.push({
            transform: `translate(${point.x + 30 * progress}px, ${point.y + 90 * Math.min(1, progress * 3) * scale}px)`
                + ` scale(${scale}) perspective(900px) rotateX(${pitch}deg) rotateZ(${heading}deg)`,
            opacity: 1 - 0.75 * Math.min(1, progress * 2),
        });
    }
    return { planeKeyframes, shadowKeyframes };
}

function headingAt(path, distance, pitch, previousHeading) {
    const before = path.getPointAtLength(Math.max(0, distance - 2));
    const after = path.getPointAtLength(distance + 2);
    const flattening = Math.cos(pitch * Math.PI / 180);
    const heading = Math.atan2(after.x - before.x, (before.y - after.y) / flattening) * 180 / Math.PI;
    const fullTurns = Math.round((previousHeading - heading) / 360);
    return heading + fullTurns * 360;
}
