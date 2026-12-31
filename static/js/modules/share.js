import { closeModal, openModal } from './modal.js';
import { showCustomAlert } from './utils.js';

const SHARE_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12v7a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-7"></path><polyline points="16 6 12 2 8 6"></polyline><line x1="12" y1="2" x2="12" y2="15"></line></svg>';

let sharedWord = null;
let cardFile = null;

export function createShareButton(item) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'share-btn';
    button.setAttribute('aria-label', `${item.word} sözcüğünü paylaş`);
    button.innerHTML = `${SHARE_ICON}<span class="share-btn-label">Paylaş</span>`;
    button.addEventListener('click', (e) => {
        e.stopPropagation();
        openShareModal(item);
    });
    return button;
}

export function setupShareModal() {
    const modal = document.getElementById('shareModal');
    if (!modal) return;

    modal.addEventListener('click', (e) => closeModal('shareModal', false, e));
    document.getElementById('shareCloseBtn').addEventListener('click', () => closeModal('shareModal', true));
    document.getElementById('shareNativeBtn').addEventListener('click', shareWithDevice);
    document.getElementById('shareCopyBtn').addEventListener('click', copyWordLink);
}

function openShareModal(item) {
    sharedWord = {
        title: `${item.word} - Yeni Sözcükler`,
        text: `${item.word}: ${item.def || item.definition}`,
        url: `${location.origin}/sozcuk/${item.slug}/`,
    };
    cardFile = null;

    const cardUrl = `/sozcuk/${item.slug}/kart.jpg`;
    const fileName = `${item.slug}.jpg`;

    const image = document.getElementById('shareCardImage');
    image.src = cardUrl;
    image.alt = `${item.word} sözcüğünün kartı`;

    const downloadLink = document.getElementById('shareDownloadLink');
    downloadLink.href = cardUrl;
    downloadLink.download = fileName;

    const deviceCanShare = Boolean(navigator.share);
    document.getElementById('shareNativeBtn').hidden = !deviceCanShare;
    if (deviceCanShare) prepareCardFile(sharedWord, cardUrl, fileName);

    openModal('shareModal');
}

async function prepareCardFile(word, cardUrl, fileName) {
    try {
        const response = await fetch(cardUrl);
        if (!response.ok) return;
        const card = await response.blob();
        if (word === sharedWord) {
            cardFile = new File([card], fileName, { type: 'image/jpeg' });
        }
    } catch {
        cardFile = null;
    }
}

async function shareWithDevice() {
    let content = sharedWord;
    if (cardFile && navigator.canShare?.({ files: [cardFile] })) {
        content = { files: [cardFile], text: `${sharedWord.text}\n${sharedWord.url}` };
    }

    try {
        await navigator.share(content);
    } catch (error) {
        if (error.name !== 'AbortError') showCustomAlert('Paylaşılamadı.', 'error');
    }
}

async function copyWordLink() {
    try {
        await navigator.clipboard.writeText(sharedWord.url);
        showCustomAlert('Bağlantı kopyalandı.');
    } catch {
        showCustomAlert('Bağlantı kopyalanamadı.', 'error');
    }
}
