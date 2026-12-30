import { state, isUserLoggedIn } from './state.js';
import { apiRequest, showCustomAlert, updateCount } from './utils.js';
import { getTurnstileToken, resetTurnstile, startTurnstileCheck, waitForTurnstileCheck } from './turnstile.js';
import { playSendAnimation } from './sendAnimations/index.js';

const CONTRIBUTION_DRAFT_KEY = 'contributionFormDraft';
const CONTRIBUTION_DRAFT_FIELDS = {
    inputWord: 'word',
    inputDef: 'definition',
    inputExample: 'example',
    inputEtymology: 'etymology',
};

function readContributionDraft() {
    try {
        return JSON.parse(localStorage.getItem(CONTRIBUTION_DRAFT_KEY) || '{}');
    } catch {
        return {};
    }
}

function hasContributionDraftContent(draft) {
    return Boolean(
        draft.word ||
        draft.definition ||
        draft.example ||
        draft.etymology ||
        (Array.isArray(draft.category_ids) && draft.category_ids.length > 0)
    );
}

export function saveContributionDraft() {
    const draft = {
        word: document.getElementById('inputWord')?.value || '',
        definition: document.getElementById('inputDef')?.value || '',
        example: document.getElementById('inputExample')?.value || '',
        etymology: document.getElementById('inputEtymology')?.value || '',
        category_ids: Array.from(state.selectedFormCategories),
        updated_at: Date.now(),
    };

    try {
        if (hasContributionDraftContent(draft)) {
            localStorage.setItem(CONTRIBUTION_DRAFT_KEY, JSON.stringify(draft));
        } else {
            localStorage.removeItem(CONTRIBUTION_DRAFT_KEY);
        }
    } catch {
    }
}

export function clearContributionDraft() {
    try {
        localStorage.removeItem(CONTRIBUTION_DRAFT_KEY);
    } catch {
    }
}

export function restoreContributionDraft({ restoreFields = true, expand = true } = {}) {
    const draft = readContributionDraft();
    if (!hasContributionDraftContent(draft)) return false;

    if (restoreFields) {
        Object.entries(CONTRIBUTION_DRAFT_FIELDS).forEach(([id, key]) => {
            const field = document.getElementById(id);
            if (field && typeof draft[key] === 'string') {
                field.value = draft[key];
            }
        });

        const defField = document.getElementById('inputDef');
        if (defField) updateCount(defField);
    }

    if (Array.isArray(draft.category_ids)) {
        state.selectedFormCategories.clear();
        draft.category_ids.forEach(id => {
            const numericId = Number(id);
            if (Number.isFinite(numericId)) state.selectedFormCategories.add(numericId);
        });
    }

    document.querySelectorAll('.category-pill').forEach(pill => {
        const id = Number(pill.dataset.categoryId);
        pill.classList.toggle('selected', state.selectedFormCategories.has(id));
    });

    if (expand) {
        const card = document.getElementById('contributionCard');
        const title = document.getElementById('contributionTitle');
        if (card && card.classList.contains('collapsed')) {
            card.classList.remove('collapsed');
            card.classList.add('expanded');
            if (title) title.innerHTML = '';
        }
    }

    return true;
}

function startWordTurnstileCheck() {
    const isFormOpen = document.getElementById('contributionCard')?.classList.contains('expanded');
    if (isFormOpen) startTurnstileCheck('contributionForm');
}

export function initWordTurnstileCheck() {
    document.addEventListener('turnstileSolved', startWordTurnstileCheck);
    startWordTurnstileCheck();
}

export function initContributionDraft() {
    restoreContributionDraft();

    Object.keys(CONTRIBUTION_DRAFT_FIELDS).forEach(id => {
        document.getElementById(id)?.addEventListener('input', saveContributionDraft);
    });
}

export function toggleContributionForm() {
    const card = document.getElementById('contributionCard');
    const title = document.getElementById('contributionTitle');

    if (card) {
        const isExpanded = card.classList.contains('expanded');

        if (isExpanded) {
            card.classList.remove('expanded');
            card.classList.add('collapsed');
            if (title) title.innerHTML = 'Katkıda Bulun <span class="toggle-icon">+</span>';
        } else {
            card.classList.remove('collapsed');
            card.classList.add('expanded');
            if (title) title.innerHTML = '';
            startWordTurnstileCheck();
        }
    }
}

export function initTopAppBar() {
    const bar = document.getElementById('topAppBar');
    if (!bar) return;

    const onScroll = () => {
        if (window.scrollY > 150) {
            bar.classList.add('is-visible');
        } else {
            bar.classList.remove('is-visible');
        }
    };

    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
}

function clearContributionForm() {
    Object.keys(CONTRIBUTION_DRAFT_FIELDS).forEach(id => {
        document.getElementById(id).value = '';
    });
    updateCount({ value: '' });

    state.selectedFormCategories.clear();
    document.querySelectorAll('.category-pill.selected').forEach(el => el.classList.remove('selected'));
    clearContributionDraft();
}

export function handleWordSubmit(e) { e.preventDefault(); submitWord(); }

export async function submitWord() {
    const w = document.getElementById('inputWord').value.trim();
    const d = document.getElementById('inputDef').value.trim();
    const ex = document.getElementById('inputExample').value.trim();
    const et = document.getElementById('inputEtymology').value.trim();

    const btn = document.querySelector(".form-card button[type='submit']");
    const turnstileToken = getTurnstileToken('contributionForm');

    if (!w || !d || !ex || !et) return showCustomAlert("Lütfen tüm alanları doldurun.", "error");

    if (!isUserLoggedIn && !turnstileToken) return showCustomAlert("Lütfen robot olmadığınızı doğrulayın.", "error");

    if (d.length > 300) return showCustomAlert("Tanım çok uzun.", "error");
    if (ex.length > 200) return showCustomAlert("Örnek cümle çok uzun.", "error");
    if (et.length > 200) return showCustomAlert("Köken bilgisi çok uzun.", "error");

    btn.disabled = true; btn.innerText = "Kaydediliyor...";
    try {
        await waitForTurnstileCheck();
        await apiRequest('/api/word', 'POST', {
            word: w,
            definition: d,
            example: ex,
            etymology: et,
            category_ids: Array.from(state.selectedFormCategories),
            cf_turnstile_response: turnstileToken
        });

        const selectedPills = Array.from(document.querySelectorAll('.category-pill.selected'));
        clearContributionForm();
        await playSendAnimation(document.getElementById('contributionForm'), {
            inputWord: w,
            inputDef: d,
            inputExample: ex,
            inputEtymology: et,
        }, selectedPills);

        showCustomAlert("Sözcük gönderildi (Onay bekleniyor)!");
        resetTurnstile('wordFormTurnstile');
    } catch (e) {
        showCustomAlert(e.message, "error");
        resetTurnstile('wordFormTurnstile');
    }
    finally {
        btn.disabled = false;
        btn.innerText = "Sözcüğü ekle";
    }
}
