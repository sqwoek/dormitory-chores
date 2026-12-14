// Student 4: small helpers shared by all pages.
// Text from the server is always inserted with textContent (never innerHTML),
// so user-supplied names and titles cannot inject HTML or scripts.
(function () {
    // el('p', {class: 'meta', text: 'Hello'}, childNode, ...)
    function el(tag, options = {}, ...children) {
        const node = document.createElement(tag);
        for (const [key, value] of Object.entries(options)) {
            if (value === undefined || value === null || value === false) continue;
            if (key === 'text') node.textContent = value;
            else if (key === 'class') node.className = value;
            else node.setAttribute(key, value === true ? '' : value);
        }
        for (const child of children) if (child) node.append(child);
        return node;
    }

    function icon(name) {
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('class', 'icon');
        svg.setAttribute('aria-hidden', 'true');
        const use = document.createElementNS('http://www.w3.org/2000/svg', 'use');
        use.setAttribute('href', 'assets/icons.svg#' + name);
        svg.append(use);
        return svg;
    }

    // Show exactly one of loading / empty / error / success inside a state box.
    // Pass nothing (or 'none') to hide all of them. An optional message replaces the default text.
    function showState(boxId, name, message) {
        const box = document.getElementById(boxId);
        if (!box) return;
        box.querySelectorAll('[data-state]').forEach(item => {
            const active = item.dataset.state === name;
            item.hidden = !active;
            if (active && message) {
                const target = item.querySelector('[data-message]') || item;
                target.textContent = message;
            }
        });
        const noMatch = box.querySelector('[data-search-empty]');
        if (noMatch) noMatch.hidden = true;
    }

    let toastTimer;
    function toast(message, isError = false) {
        const node = document.getElementById('toast');
        if (!node) return;
        node.textContent = message;
        node.classList.toggle('error', isError);
        node.hidden = false;
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => { node.hidden = true; }, 3500);
    }

    // Disable the submit button while a request runs, so a double click cannot send it twice.
    async function withBusy(form, work) {
        const button = form.querySelector('[type="submit"]');
        const label = button ? button.textContent : '';
        if (button) { button.disabled = true; button.setAttribute('aria-busy', 'true'); }
        try {
            return await work();
        } finally {
            if (button) { button.disabled = false; button.removeAttribute('aria-busy'); button.textContent = label; }
        }
    }

    function formatDate(value) {
        const date = new Date(value);
        if (Number.isNaN(date.getTime())) return '';
        return date.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
    }

    function initial(name) {
        return (String(name || '?').trim()[0] || '?').toUpperCase();
    }

    window.UI = { el, icon, showState, toast, withBusy, formatDate, initial };
})();
