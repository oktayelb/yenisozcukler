import { state } from './state.js';
import { apiRequest, updatePageMeta } from './utils.js';
import { fetchWords } from './feed.js';
import { animateAndOpenCommentView, closeCommentView } from './comments.js';
import { clearRandomMode } from './randomWord.js';
import { showPane } from './wordIndex.js';

export let isRouterDispatching = false;

function matchRoute(path) {
    let m;
    m = path.match(/^\/sozcuk\/([\w-]+)\/?$/);
    if (m) return { name: 'word', slug: m[1] };

    m = path.match(/^\/kategori\/([\w-]+)\/?$/);
    if (m) return { name: 'category', slug: m[1] };

    return { name: 'home' };
}

export function navigateTo(url, { replace = false } = {}) {
    if (url === location.pathname) return;
    if (replace) history.replaceState(null, '', url);
    else history.pushState(null, '', url);
    dispatch();
}

function dispatch() {
    isRouterDispatching = true;
    try {
        const route = matchRoute(location.pathname);

        switch (route.name) {
            case 'word':
                handleWordRoute(route.slug);
                break;
            case 'category':
                handleCategoryRoute(route.slug);
                break;
            default:
                handleHomeRoute();
                break;
        }
    } finally {
        isRouterDispatching = false;
    }
}

function applyCategoryUI(slug) {
    const cat = state.allCategories.find(c => c.slug === slug);
    const name = cat ? cat.name : slug;
    const description = cat ? cat.description : '';

    const banner = document.getElementById('activeFilterBanner');
    const nameDisplay = document.getElementById('filterNameDisplay');
    const descDisplay = document.getElementById('filterDescDisplay');
    if (banner) {
        banner.style.display = 'flex';
        if (nameDisplay) nameDisplay.innerText = name;
        if (descDisplay) {
            if (description) {
                descDisplay.innerText = description;
                descDisplay.style.display = 'block';
            } else {
                descDisplay.style.display = 'none';
            }
        }
    }

    updatePageMeta(
        `${name} - Yeni Sözcükler`,
        description || `${name} kategorisindeki yeni Türkçe sözcükler.`
    );
}

function handleHomeRoute() {
    if (state.activeCardClone) closeCommentView();

    if (clearRandomMode() && !state.activeCategorySlug) {
        state.currentPage = 1;
        updatePageMeta();
        fetchWords(state.currentPage);
        return;
    }

    if (state.activeCategorySlug) {
        state.activeCategorySlug = null;
        state.currentPage = 1;

        const banner = document.getElementById('activeFilterBanner');
        if (banner) banner.style.display = 'none';

        updatePageMeta();
        fetchWords(state.currentPage);
    }
}

async function handleWordRoute(wordSlug) {
    const card = document.querySelector(`.word-card[data-slug="${wordSlug}"]`);
    if (card) {
        if (state.activeCardClone && state.currentWordId === card.dataset.id * 1) return;
        if (state.activeCardClone) {
            closeCommentView();
            await new Promise(r => setTimeout(r, 420));
        }
        card.click();
        return;
    }

    if (state.activeCardClone && state.currentWordSlug === wordSlug) return;

    if (state.activeCardClone) {
        closeCommentView();
        await new Promise(r => setTimeout(r, 420));
    }

    try {
        const data = await apiRequest(`/api/word-by-slug/${wordSlug}`);
        const w = data.word;
        state.currentWordSlug = wordSlug;
        updatePageMeta(
            `${w.word} - Yeni Sözcükler`,
            w.def || w.definition
        );
        animateAndOpenCommentView(
            null, w.id, w.word,
            w.def || w.definition,
            w.example || '',
            w.etymology || '',
            true
        );
    } catch {
        navigateTo('/', { replace: true });
    }
}

function handleCategoryRoute(slug) {
    if (state.activeCardClone) closeCommentView();
    showPane('feed');
    clearRandomMode();

    if (state.activeCategorySlug === slug) return;

    state.activeCategorySlug = slug;
    state.currentPage = 1;

    window.scrollTo({ top: 0, behavior: 'smooth' });

    const cat = state.allCategories.find(c => c.slug === slug);
    const name = cat ? cat.name : slug;
    const description = cat ? cat.description : '';

    const banner = document.getElementById('activeFilterBanner');
    const nameDisplay = document.getElementById('filterNameDisplay');
    const descDisplay = document.getElementById('filterDescDisplay');
    if (banner) {
        banner.style.display = 'flex';
        if (nameDisplay) nameDisplay.innerText = name;
        if (descDisplay) {
            if (description) {
                descDisplay.innerText = description;
                descDisplay.style.display = 'block';
            } else {
                descDisplay.style.display = 'none';
            }
        }
    }

    updatePageMeta(
        `${name} - Yeni Sözcükler`,
        description || `${name} kategorisindeki yeni Türkçe sözcükler.`
    );

    fetchWords(state.currentPage);
}

export function initRouter() {
    window.addEventListener('popstate', () => dispatch());

    const route = matchRoute(location.pathname);

    if (route.name === 'category') {
        state.activeCategorySlug = route.slug;

        setTimeout(() => applyCategoryUI(route.slug), 350);
    } else if (route.name !== 'home') {
        setTimeout(() => dispatch(), 350);
    }

    return route;
}
