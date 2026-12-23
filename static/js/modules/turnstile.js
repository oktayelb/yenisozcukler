import { isUserLoggedIn } from './state.js';
import { apiRequest } from './utils.js';

const checkedTokens = new Set();
let pendingCheck = Promise.resolve();

export function getTurnstileToken(formId) {
    return document.querySelector(`#${formId} [name="cf-turnstile-response"]`)?.value;
}

export function startTurnstileCheck(formId) {
    if (isUserLoggedIn) return;

    const token = getTurnstileToken(formId);
    if (!token || checkedTokens.has(token)) return;

    checkedTokens.add(token);
    pendingCheck = apiRequest('/api/turnstile-check', 'POST', {
        cf_turnstile_response: token
    }).catch(() => {});
}

export function waitForTurnstileCheck() {
    return pendingCheck;
}

export function resetTurnstile(widgetId) {
    const widget = document.getElementById(widgetId);
    if (widget && window.turnstile) window.turnstile.reset(widget);
}
