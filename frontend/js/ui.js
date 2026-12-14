// Student 3: interface behaviour only. No API, storage or business logic.
// (Student 4 removed the expense-specific code and the preview submit fallback;
// forms are now handled by js/auth.js, js/dashboard.js and js/room.js.)
const tabs = document.querySelectorAll('[role="tab"]');

// Open and close native dialogs (Escape is supported by the browser).
document.querySelectorAll('[data-open]').forEach(button => {
    button.addEventListener('click', () => {
        document.getElementById(button.dataset.open).showModal();
    });
});

document.querySelectorAll('[data-close]').forEach(button => {
    button.addEventListener('click', () => button.closest('dialog').close());
});

// Show or hide passwords.
document.querySelectorAll('[data-password]').forEach(button => {
    button.addEventListener('click', () => {
        const input = document.getElementById(button.dataset.password);
        const visible = input.type === 'password';
        input.type = visible ? 'text' : 'password';
        button.setAttribute('aria-pressed', String(visible));
        button.setAttribute('aria-label', visible ? 'Hide password' : 'Show password');
    });
});

// Switch group tabs; support keyboard navigation as well as clicks.
function selectTab(selected) {
    tabs.forEach(tab => {
        const active = tab === selected;
        tab.setAttribute('aria-selected', String(active));
        tab.tabIndex = active ? 0 : -1;
        document.getElementById(tab.getAttribute('aria-controls')).hidden = !active;
    });
}

tabs.forEach((tab, index) => {
    tab.addEventListener('click', () => selectTab(tab));
    tab.addEventListener('keydown', event => {
        let next = index;
        if (event.key === 'ArrowRight') next = (index + 1) % tabs.length;
        else if (event.key === 'ArrowLeft') next = (index + tabs.length - 1) % tabs.length;
        else if (event.key === 'Home') next = 0;
        else if (event.key === 'End') next = tabs.length - 1;
        else return;
        event.preventDefault();
        selectTab(tabs[next]);
        tabs[next].focus();
    });
});

// Copy the displayed invitation code.
const copy = document.getElementById('copy-code');
if (copy) copy.addEventListener('click', async () => {
    const code = document.getElementById('room-code').textContent.trim();
    const toast = document.getElementById('toast');
    try {
        await navigator.clipboard.writeText(code);
        toast.textContent = 'Invite code copied.';
    } catch {
        toast.textContent = 'Copy this code manually: ' + code;
    }
    toast.hidden = false;
    setTimeout(() => { toast.hidden = true; }, 3500);
});

// Local form validation only.
const confirmPassword = document.getElementById('confirm-password');
if (confirmPassword) {
    const password = document.getElementById('password');
    function validatePassword() {
        confirmPassword.setCustomValidity(password.value === confirmPassword.value ? '' : 'Passwords do not match.');
    }
    password.addEventListener('input', validatePassword);
    confirmPassword.addEventListener('input', validatePassword);
}
