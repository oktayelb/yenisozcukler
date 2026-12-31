const presetCss = JSON.parse(document.getElementById('presetCss').textContent);
const lightSelect = document.getElementById('id_light_preset');
const darkSelect = document.getElementById('id_dark_preset');
const presetButtons = document.querySelectorAll('.scheme-preset button');
const previews = document.querySelectorAll('.scheme-window iframe');
const startDay = document.getElementById('id_starts_on');
const endDay = document.getElementById('id_ends_on');

function paintPreview(preview) {
    const site = preview.contentDocument;
    const siteColors = site.getElementById('colorScheme');
    if (!siteColors) return;

    siteColors.textContent = presetCss[lightSelect.value].light + presetCss[darkSelect.value].dark;
    site.body.classList.toggle('dark-mode', preview.dataset.mode === 'dark');
}

function markSelectedPresets() {
    presetButtons.forEach(button => {
        const isLight = button.dataset.preset === lightSelect.value;
        const isDark = button.dataset.preset === darkSelect.value;
        const selected = { light: isLight, dark: isDark, both: isLight && isDark };
        button.setAttribute('aria-pressed', selected[button.dataset.mode]);
    });
}

function showSelection() {
    markSelectedPresets();
    previews.forEach(paintPreview);
}

function openCalendar(event) {
    event.preventDefault();
    event.currentTarget.showPicker();
}

function limitEndDay() {
    endDay.min = startDay.value;
}

presetButtons.forEach(button => {
    button.addEventListener('click', () => {
        const { preset, mode } = button.dataset;
        if (mode !== 'dark') lightSelect.value = preset;
        if (mode !== 'light') darkSelect.value = preset;
        showSelection();
    });
});

lightSelect.addEventListener('change', showSelection);
darkSelect.addEventListener('change', showSelection);

previews.forEach(preview => {
    preview.addEventListener('load', () => paintPreview(preview));
    preview.src = '/?kutlama=yok';
});

startDay.addEventListener('click', openCalendar);
endDay.addEventListener('click', openCalendar);
startDay.addEventListener('change', limitEndDay);

markSelectedPresets();
limitEndDay();
