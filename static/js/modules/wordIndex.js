import { apiRequest } from './utils.js';
import { navigateTo } from './router.js';

const TURKISH_LETTERS = [
    'A', 'B', 'C', 'Ç', 'D', 'E', 'F', 'G', 'Ğ', 'H', 'I', 'İ', 'J', 'K', 'L',
    'M', 'N', 'O', 'Ö', 'P', 'R', 'S', 'Ş', 'T', 'U', 'Ü', 'V', 'Y', 'Z',
];
const OTHER_LETTER = '#';
const FEED_PANE = 'feed';

let allEntries = [];
let activeSlug = null;

export async function setupWordIndex() {
    setupPaneTabs();

    try {
        const data = await apiRequest('/api/word-index');
        allEntries = data.words || [];
    } catch (e) {
        showIndexMessage('Sözcük listesi yüklenemedi.');
        return;
    }

    const searchInput = document.getElementById('mainSearchInput');
    renderWordIndex(searchInput ? searchInput.value : '');

    if (searchInput) {
        searchInput.addEventListener('input', () => renderWordIndex(searchInput.value));
    }
    const clearSearchBtn = document.getElementById('clearSearchBtn');
    if (clearSearchBtn) {
        clearSearchBtn.addEventListener('click', () => renderWordIndex(''));
    }
}

export function renderWordIndex(query) {
    const list = document.getElementById('wordIndexList');
    if (!list) return;

    const matches = findMatchingEntries(query);
    updateCounts(matches.length);
    list.innerHTML = '';

    if (matches.length === 0) {
        renderLetterBar(new Set());
        showIndexMessage('Eşleşen sözcük yok.');
        return;
    }

    const lettersWithWords = new Set();
    const fragment = document.createDocumentFragment();
    let currentLetter = null;

    matches.forEach(entry => {
        if (entry.letter !== currentLetter) {
            currentLetter = entry.letter;
            lettersWithWords.add(currentLetter);
            fragment.appendChild(createLetterHeading(currentLetter));
        }
        fragment.appendChild(createIndexItem(entry));
    });

    list.appendChild(fragment);
    renderLetterBar(lettersWithWords);
}

export function pickRandomSlug(excludedSlug) {
    const otherEntries = allEntries.filter(entry => entry.slug !== excludedSlug);
    if (otherEntries.length === 0) return null;

    const randomPosition = Math.floor(Math.random() * otherEntries.length);
    return otherEntries[randomPosition].slug;
}

export function showPane(pane) {
    const layout = document.getElementById('dictionaryLayout');
    if (!layout) return;

    const showingFeed = pane === FEED_PANE;
    layout.classList.toggle('show-feed', showingFeed);
    document.body.classList.toggle('index-pane-active', !showingFeed);

    document.querySelectorAll('.pane-tab').forEach(tab => {
        const isActive = tab.getAttribute('data-pane') === pane;
        tab.classList.toggle('active', isActive);
        tab.setAttribute('aria-selected', isActive ? 'true' : 'false');
    });
}

function setupPaneTabs() {
    document.querySelectorAll('.pane-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            showPane(tab.getAttribute('data-pane'));
            window.scrollTo({ top: 0 });
        });
    });
}

function findMatchingEntries(query) {
    const normalizedQuery = normalizeForSearch(query.trim());
    if (!normalizedQuery) return allEntries;

    return allEntries.filter(entry => {
        const word = normalizeForSearch(entry.word);
        const definition = normalizeForSearch(entry.definition);
        return word.includes(normalizedQuery) || definition.includes(normalizedQuery);
    });
}

function normalizeForSearch(text) {
    return (text || '').toLocaleLowerCase('tr-TR');
}

function updateCounts(matchCount) {
    const total = allEntries.length;
    let label = `${total} sözcük`;
    if (matchCount !== total) {
        label = `${matchCount} / ${total}`;
    }

    const count = document.getElementById('wordIndexCount');
    if (count) count.textContent = label;

    const tabCount = document.getElementById('wordIndexTabCount');
    if (tabCount) tabCount.textContent = matchCount;
}

function createLetterHeading(letter) {
    const heading = document.createElement('div');
    heading.className = 'word-index-letter-heading';
    heading.id = letterHeadingId(letter);
    heading.textContent = letter;
    return heading;
}

function createIndexItem(entry) {
    const link = document.createElement('a');
    link.className = 'word-index-item';
    link.href = `/sozcuk/${entry.slug}/`;
    link.title = entry.definition;
    if (entry.slug === activeSlug) link.classList.add('active');

    const name = document.createElement('span');
    name.className = 'word-index-name';
    name.textContent = entry.word;
    link.appendChild(name);

    const definition = document.createElement('span');
    definition.className = 'word-index-def';
    definition.textContent = entry.definition;
    link.appendChild(definition);

    link.addEventListener('click', (e) => {
        if (e.ctrlKey || e.metaKey || e.shiftKey || e.button !== 0) return;
        e.preventDefault();
        markActiveItem(link, entry.slug);
        navigateTo(`/sozcuk/${entry.slug}/`);
    });

    return link;
}

function markActiveItem(link, slug) {
    activeSlug = slug;
    document.querySelectorAll('.word-index-item.active').forEach(item => {
        item.classList.remove('active');
    });
    link.classList.add('active');
}

function renderLetterBar(lettersWithWords) {
    const bar = document.getElementById('wordIndexLetters');
    if (!bar) return;
    bar.innerHTML = '';

    const letters = TURKISH_LETTERS.slice();
    if (lettersWithWords.has(OTHER_LETTER)) letters.push(OTHER_LETTER);

    letters.forEach(letter => {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'word-index-letter';
        button.textContent = letter;

        if (lettersWithWords.has(letter)) {
            button.addEventListener('click', () => scrollToLetter(letter));
        } else {
            button.disabled = true;
        }
        bar.appendChild(button);
    });
}

function scrollToLetter(letter) {
    const list = document.getElementById('wordIndexList');
    const heading = document.getElementById(letterHeadingId(letter));
    if (!list || !heading) return;

    const listHasOwnScroll = list.scrollHeight > list.clientHeight;
    if (listHasOwnScroll) {
        list.scrollTo({ top: heading.offsetTop, behavior: 'smooth' });
        return;
    }

    const letterBar = document.getElementById('wordIndexLetters');
    const letterBarHeight = letterBar ? letterBar.offsetHeight : 0;
    const headingTop = heading.getBoundingClientRect().top + window.scrollY;
    window.scrollTo({ top: headingTop - letterBarHeight - 8, behavior: 'smooth' });
}

function letterHeadingId(letter) {
    if (letter === OTHER_LETTER) return 'index-letter-other';
    return `index-letter-${letter}`;
}

function showIndexMessage(message) {
    const list = document.getElementById('wordIndexList');
    if (!list) return;
    list.innerHTML = '';

    const note = document.createElement('div');
    note.className = 'word-index-message';
    note.textContent = message;
    list.appendChild(note);
}
