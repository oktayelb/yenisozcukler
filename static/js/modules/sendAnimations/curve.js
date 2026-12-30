export function pointOnCurve(progress, firstControl, secondControl, end) {
    const remaining = 1 - progress;
    return 3 * remaining * remaining * progress * firstControl
        + 3 * remaining * progress * progress * secondControl
        + progress * progress * progress * end;
}
