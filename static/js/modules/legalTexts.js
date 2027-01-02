import { apiRequest } from './utils.js';
import { closeModal, showKvkkInfo } from './modal.js';
import { handleLogout } from './auth.js';

export function setupLegalTexts() {
    document.querySelectorAll('.legal-texts-link').forEach(link => {
        link.addEventListener('click', showKvkkInfo);
    });
    document.getElementById('acceptLegalTextsBtn')?.addEventListener('click', acceptLegalTexts);
    document.getElementById('declineLegalTextsBtn')?.addEventListener('click', handleLogout);
}

function acceptLegalTexts() {
    const button = document.getElementById('acceptLegalTextsBtn');
    const errorMessage = document.getElementById('legalTextsErrorMsg');
    button.disabled = true;
    errorMessage.style.display = 'none';

    apiRequest('/api/legal-texts/accept', 'POST')
    .then(() => closeModal('legalTextsUpdateModal', true))
    .catch(error => {
        errorMessage.innerText = error.message;
        errorMessage.style.display = 'block';
    })
    .finally(() => { button.disabled = false; });
}
