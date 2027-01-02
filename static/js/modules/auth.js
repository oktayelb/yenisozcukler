import { state, isUserLoggedIn } from './state.js';
import { apiRequest } from './utils.js';
import { openModal, closeModal } from './modal.js';
import { openProfileModal } from './profile.js';
import { submitWord } from './form.js';
import { getTurnstileToken, resetTurnstile, startTurnstileCheck, waitForTurnstileCheck } from './turnstile.js';

const RESERVED_USERNAMES = [
    'admin', 'administrator', 'moderator', 'mod', 'sistem', 'system', 
    'root', 'anonim', 'anonymous', 'support', 'destek', 'yenisozcukler'
];

export function openAuthModal() {
    toggleAuthMode('login');
    openModal('authModal');
    startAuthTurnstileCheck();
}

function startAuthTurnstileCheck() {
    const isAuthModalOpen = document.getElementById('authModal')?.classList.contains('show');
    if (isAuthModalOpen) startTurnstileCheck('authForm');
}

export function toggleAuthMode(mode) {
    state.currentAuthMode = mode;

    const tabLogin = document.getElementById('tabLogin');
    const tabRegister = document.getElementById('tabRegister');
    const confirmGroup = document.getElementById('confirmPassGroup');
    const legalTextsGroup = document.getElementById('legalTextsGroup');
    const subtitle = document.getElementById('authSubtitle');
    const btn = document.getElementById('authSubmitBtn');
    const errorMsg = document.getElementById('authErrorMsg');

    if (errorMsg) errorMsg.style.display = 'none';

    if (mode === 'login') {
        if (tabLogin) tabLogin.classList.add('active');
        if (tabRegister) tabRegister.classList.remove('active');

        if (confirmGroup) confirmGroup.style.display = 'none';
        if (legalTextsGroup) legalTextsGroup.style.display = 'none';
        if (subtitle) subtitle.innerText = "Sözcüklerine adını eklemek ve oy vermek için giriş yap.";
        if (btn) btn.innerText = "Giriş Yap";
    } else {
        if (tabRegister) tabRegister.classList.add('active');
        if (tabLogin) tabLogin.classList.remove('active');

        if (confirmGroup) confirmGroup.style.display = 'block';
        if (legalTextsGroup) legalTextsGroup.style.display = 'flex';
        if (subtitle) subtitle.innerText = "Yeni bir hesap oluştur ve aramıza katıl!";
        if (btn) btn.innerText = "Kayıt Ol";
    }
}

export function setupAuthTriggers() {
    document.addEventListener('turnstileSolved', startAuthTurnstileCheck);

    ['inputWord', 'inputDef', 'inputExample', 'inputEtymology'].forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.addEventListener('keydown', (e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    submitWord();
                }
            });
        }
    });

    ['authUsername', 'authPassword', 'authPasswordConfirm'].forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.addEventListener('keydown', (e) => {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    handleAuthSubmit();
                }
            });
        }
    });

    const authorBtn = document.getElementById('authorTrigger');
    if (authorBtn) {
        authorBtn.addEventListener('click', (e) => {
            e.preventDefault();
            if (!isUserLoggedIn) {
                openAuthModal();
            } else {
                openProfileModal(state.currentUserUsername);
            }
        });
    }
}

export function handleAuthSubmit() {
    const u = document.getElementById('authUsername').value.trim();
    const p = document.getElementById('authPassword').value.trim();
    const pConfirm = document.getElementById('authPasswordConfirm').value.trim();
    const acceptedLegalTexts = document.getElementById('authLegalTexts').checked;
    const t = getTurnstileToken('authForm');
    const err = document.getElementById('authErrorMsg');
    const btn = document.getElementById('authSubmitBtn');

    if (err) err.style.display = 'none';

    if (!u || !p) {
        if (err) { err.innerText = "Kullanıcı adı ve şifre gerekli."; err.style.display = 'block'; }
        return;
    }

    if (u.length > 30) {
        if (err) { err.innerText = "Kullanıcı adı en fazla 30 karakter olabilir."; err.style.display = 'block'; }
        return;
    }

    if (state.currentAuthMode === 'register' && RESERVED_USERNAMES.includes(u.toLowerCase())) {
        if (err) { err.innerText = "Bu kullanıcı adı sistem tarafından ayrılmıştır."; err.style.display = 'block'; }
        return;
    }

    if (state.currentAuthMode === 'register') {
        if (p.length < 6) {
            if (err) { err.innerText = "Şifre en az 6 karakter olmalı."; err.style.display = 'block'; }
            return;
        }
        if (p.length > 60) {
            if (err) { err.innerText = "Şifre en fazla 60 karakter olabilir."; err.style.display = 'block'; }
            return;
        }
        if (p !== pConfirm) {
            if (err) { err.innerText = "Şifreler eşleşmiyor."; err.style.display = 'block'; }
            return;
        }
        if (!acceptedLegalTexts) {
            if (err) { err.innerText = "Kayıt olmak için yasal metinleri kabul etmelisiniz."; err.style.display = 'block'; }
            return;
        }
    }

    if (!t && window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1') {
        if (err) { err.innerText = "Robot doğrulaması gerekli."; err.style.display = 'block'; }
        return;
    }

    btn.disabled = true;
    btn.innerText = "İşleniyor...";

    const endpoint = state.currentAuthMode === 'login' ? '/api/login' : '/api/register';

    waitForTurnstileCheck()
    .then(() => apiRequest(endpoint, 'POST', {
        username: u,
        password: p,
        accepted_legal_texts: acceptedLegalTexts,
        cf_turnstile_response: t
    }))
    .then(data => {
        closeModal('authModal', true);
        window.location.reload();
    })
    .catch(e => {
        if (err) { err.innerText = e.message; err.style.display = 'block'; }
        resetTurnstile('authFormTurnstile');
    })
    .finally(() => {
        btn.disabled = false;
        btn.innerText = state.currentAuthMode === 'login' ? "Giriş Yap" : "Kayıt Ol";
    });
}

export function handleLogout() {
    apiRequest('/api/logout', 'POST').finally(() => window.location.reload());
}