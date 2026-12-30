const LETTER_MARKUP = `
    <div class="letter-shadow"></div>

    <div class="letter-behind">
        <svg class="letter-open-flap" viewBox="0 0 300 118">
            <defs>
                <pattern id="letterLining" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
                    <path class="letter-lining-line" d="M0 0V9"/>
                </pattern>
            </defs>
            <path class="letter-paper" d="M4 118L138 8Q150 -2 162 8L296 118Z"/>
            <path class="letter-lining" d="M24 118L140 22Q150 14 160 22L276 118Z"/>
        </svg>
        <svg class="letter-back" viewBox="0 0 300 190">
            <rect class="letter-paper" width="300" height="190" rx="6"/>
            <rect class="letter-lining" x="10" width="280" height="180"/>
            <rect class="letter-inner-shade" width="300" height="190" rx="6"/>
        </svg>
    </div>

    <div class="letter-card">
        <div class="letter-card-paper"></div>
        <div class="letter-card-line letter-card-word" data-field="inputWord"></div>
        <div class="letter-card-line letter-card-etymology" data-field="inputEtymology"></div>
        <div class="letter-card-line letter-card-definition" data-field="inputDef"></div>
        <div class="letter-card-line letter-card-example" data-field="inputExample"></div>
    </div>

    <div class="letter-front">
        <svg class="letter-pocket" viewBox="0 0 300 190">
            <path class="letter-paper" d="M0 5Q0 0 5 4L156 112L6 190Q0 190 0 184Z"/>
            <path class="letter-paper" d="M300 5Q300 0 295 4L144 112L294 190Q300 190 300 184Z"/>
            <path class="letter-side-shade" d="M0 5Q0 0 5 4L156 112L6 190Q0 190 0 184Z"/>
            <path class="letter-side-shade" d="M300 5Q300 0 295 4L144 112L294 190Q300 190 300 184Z"/>
            <path class="letter-paper letter-bottom-fold" d="M3 188L137 98Q150 89 163 98L297 188Q296 190 293 190H7Q4 190 3 188Z"/>
        </svg>
        <svg class="letter-closed-flap" viewBox="0 0 300 118">
            <path class="letter-paper" d="M2 3Q3 0 7 0H293Q297 0 298 3L162 110Q150 120 138 110Z"/>
        </svg>
        <svg class="letter-seal" viewBox="0 0 48 48">
            <path class="letter-seal-wax" d="M24 2C29 1 32 4 36 6C41 8 45 12 45 18C45 22 47 25 46 30C44 36 40 38 37 42C33 46 28 46 23 46C18 47 13 45 9 41C5 38 2 34 3 28C3 24 1 20 3 15C5 9 10 8 14 5C17 3 20 2 24 2Z"/>
            <circle class="letter-seal-rim" cx="24" cy="24" r="16"/>
            <text class="letter-seal-initials" x="23.5" y="31">YS</text>
        </svg>
    </div>`;

const FLIGHT_STEPS = 40;

export async function playLetterAnimation(form, fieldTexts) {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

    const title = document.getElementById('mainTitle');
    const letter = createLetter(form, fieldTexts);

    form.classList.add('is-sending');
    await writeCard(letter);
    await bringEnvelope(letter);
    await insertCard(letter);
    await closeFlap(letter);
    await pressSeal(letter);
    form.classList.remove('is-sending');
    await flyTo(letter, title);

    letter.remove();
    play(title, { scale: [1, 1.04, 1] }, { duration: 420, easing: 'ease-out' });
}

function play(element, keyframes, options) {
    return element.animate(keyframes, { fill: 'both', ...options }).finished;
}

function createLetter(form, fieldTexts) {
    const letter = document.createElement('div');
    letter.className = 'letter';
    letter.setAttribute('aria-hidden', 'true');
    letter.innerHTML = LETTER_MARKUP;
    letter.querySelectorAll('.letter-card-line').forEach(line => {
        line.textContent = fieldTexts[line.dataset.field];
    });
    document.body.appendChild(letter);

    const formRect = form.getBoundingClientRect();
    const spaceAbove = 230;
    const spaceBelow = 130;
    const formCenterY = formRect.top + formRect.height / 2 + 50;
    const centerY = Math.max(spaceAbove, Math.min(formCenterY, window.innerHeight - spaceBelow));
    const centerX = formRect.left + formRect.width / 2;

    letter.style.left = `${centerX - letter.offsetWidth / 2}px`;
    letter.style.top = `${centerY - letter.offsetHeight / 2}px`;
    return letter;
}

async function writeCard(letter) {
    const paper = letter.querySelector('.letter-card-paper');
    const lines = Array.from(letter.querySelectorAll('.letter-card-line'));

    const paperArrives = play(paper, {
        opacity: [0, 1],
        transform: ['translateY(26px) scale(0.95)', 'none'],
    }, { duration: 420, easing: 'cubic-bezier(0.2, 0.8, 0.3, 1)' });

    const linesArrive = lines.map((line, index) => play(line, {
        transform: [transformToField(line), 'none'],
    }, { duration: 560, delay: index * 50, easing: 'cubic-bezier(0.45, 0, 0.15, 1)' }));

    await Promise.all([paperArrives, ...linesArrive]);
}

function transformToField(line) {
    const field = document.getElementById(line.dataset.field);
    const fieldStyle = getComputedStyle(field);
    const fieldRect = field.getBoundingClientRect();
    const lineRect = line.getBoundingClientRect();

    const x = fieldRect.left + parseFloat(fieldStyle.paddingLeft) - lineRect.left;
    const y = fieldRect.top + parseFloat(fieldStyle.paddingTop) - lineRect.top;
    const sameFontSize = parseFloat(fieldStyle.fontSize) / parseFloat(getComputedStyle(line).fontSize);
    const sameWidth = fieldRect.width / lineRect.width;
    const scale = Math.min(sameFontSize, sameWidth);
    return `translate(${x}px, ${y}px) scale(${scale})`;
}

async function bringEnvelope(letter) {
    const card = letter.querySelector('.letter-card');
    const envelopeParts = letter.querySelectorAll('.letter-shadow, .letter-behind, .letter-front');

    const envelopeArrives = Array.from(envelopeParts).map(part => play(part, {
        opacity: [0, 1, 1],
        translate: ['0 90px', '0 20px', '0 0'],
    }, { duration: 460, delay: 120, easing: 'cubic-bezier(0.2, 0.7, 0.2, 1)' }));

    const cardLifts = play(card, {
        translate: ['0 -70px', '0 -158px'],
        rotate: ['0deg', '-2deg'],
    }, { duration: 480, delay: 100, easing: 'cubic-bezier(0.4, 0, 0.2, 1)' });

    await Promise.all([cardLifts, ...envelopeArrives]);
}

async function insertCard(letter) {
    await play(letter.querySelector('.letter-card'), {
        translate: ['0 -158px', '0 0'],
        rotate: ['-2deg', '0deg'],
    }, { duration: 420, easing: 'cubic-bezier(0.55, 0, 0.35, 1)' });

    play(letter, { translate: ['0 0', '0 4px', '0 0'] }, { duration: 200, easing: 'ease-out' });
}

async function closeFlap(letter) {
    await play(letter.querySelector('.letter-open-flap'), {
        transform: ['perspective(700px) rotateX(0deg)', 'perspective(700px) rotateX(-90deg)'],
        filter: ['brightness(1)', 'brightness(0.82)'],
    }, { duration: 180, easing: 'ease-in' });

    await play(letter.querySelector('.letter-closed-flap'), {
        visibility: ['visible', 'visible'],
        transform: ['perspective(700px) rotateX(90deg)', 'perspective(700px) rotateX(0deg)'],
        filter: ['brightness(0.82)', 'brightness(1)'],
    }, { duration: 230, easing: 'cubic-bezier(0.2, 0.6, 0.3, 1)' });
}

async function pressSeal(letter) {
    await play(letter.querySelector('.letter-seal'), {
        opacity: [0, 1, 1],
        scale: [2, 1.4, 1],
    }, { duration: 220, easing: 'cubic-bezier(0.6, 0, 0.9, 0.6)' });

    await play(letter, { scale: [1, 0.975, 1] }, { duration: 200, easing: 'ease-out' });
}

async function flyTo(letter, target) {
    play(letter.querySelector('.letter-shadow'), {
        opacity: [1, 0],
        translate: ['0 0', '0 70px'],
    }, { duration: 420, easing: 'ease-in' });

    await play(letter, flightKeyframes(letter, target), {
        duration: 1050,
        easing: 'cubic-bezier(0.45, 0, 0.5, 1)',
    });
}

function flightKeyframes(letter, target) {
    const letterRect = letter.getBoundingClientRect();
    const targetRect = target.getBoundingClientRect();
    const endX = targetRect.left + targetRect.width / 2 - (letterRect.left + letterRect.width / 2);
    const endY = targetRect.top + targetRect.height / 2 - (letterRect.top + letterRect.height / 2);
    const swing = Math.min(260, window.innerWidth * 0.3);

    const keyframes = [];
    for (let step = 0; step <= FLIGHT_STEPS; step++) {
        const progress = step / FLIGHT_STEPS;
        const x = pointOnCurve(progress, swing, swing, endX);
        const y = pointOnCurve(progress, 50, endY * 0.9, endY);
        const scale = 1 / (1 + 6 * progress * progress);
        const airborne = Math.sin(Math.PI * progress);
        const lean = 14 * Math.cos(Math.PI * progress) * airborne;

        keyframes.push({
            transform: `translate(${x}px, ${y}px) scale(${scale}) perspective(900px)`
                + ` rotateX(${28 * airborne}deg) rotateY(${-22 * airborne}deg) rotateZ(${lean}deg)`,
            opacity: Math.min(1, (1 - progress) / 0.12),
        });
    }
    return keyframes;
}

function pointOnCurve(progress, firstControl, secondControl, end) {
    const remaining = 1 - progress;
    return 3 * remaining * remaining * progress * firstControl
        + 3 * remaining * progress * progress * secondControl
        + progress * progress * progress * end;
}
