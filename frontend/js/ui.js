// Student 3: interface behaviour only. No API, storage or business logic.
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

// Filter only the visible list, without changing data.
function setupSearch(inputId, listId, stateId) {
    const input = document.getElementById(inputId);
    if (!input) return;
    input.addEventListener('input', () => {
        const query = input.value.trim().toLowerCase();
        const rows = document.getElementById(listId).children;
        let matches = 0;
        for (const row of rows) {
            row.hidden = !row.textContent.toLowerCase().includes(query);
            if (!row.hidden) matches++;
        }
        document.querySelector('#' + stateId + ' [data-search-empty]').hidden =
            !query || !rows.length || matches > 0;
    });
}
setupSearch('group-search', 'group-list', 'group-state');
setupSearch('expense-search', 'expense-list', 'expense-state');

// Open an empty expense form or fill it from the selected expense row.
const expenseForm = document.getElementById('expense-form');
function openExpense(row) {
    expenseForm.reset();
    expenseForm.elements.expense_id.value = row ? row.dataset.expenseId : '';
    expenseForm.dataset.action = row ? 'update-expense' : 'create-expense';
    document.getElementById('expense-dialog-title').textContent = row ? 'Edit expense' : 'Add expense';
    document.getElementById('expense-error').textContent = '';
    if (row) {
        expenseForm.elements.description.value = row.dataset.description;
        expenseForm.elements.amount.value = row.dataset.amount;
        expenseForm.elements.payer_id.value = row.dataset.payerId;
        const participants = row.dataset.participants.split(',');
        expenseForm.querySelectorAll('[name="participant_ids"]').forEach(input => {
            input.checked = participants.includes(input.value);
        });
    }
    document.getElementById('expense-dialog').showModal();
}

if (expenseForm) {
    document.getElementById('add-expense').addEventListener('click', () => openExpense());
    document.getElementById('expense-list').addEventListener('click', event => {
        const row = event.target.closest('[data-expense-id]');
        if (!row) return;
        if (event.target.closest('[data-edit]')) openExpense(row);
        if (event.target.closest('[data-delete]')) {
            document.getElementById('delete-form').elements.expense_id.value = row.dataset.expenseId;
            document.getElementById('delete-description').textContent = row.dataset.description;
            document.getElementById('delete-error').textContent = '';
            document.getElementById('delete-dialog').showModal();
        }
    });
}

// Copy the displayed invitation code.
const copy = document.getElementById('copy-code');
if (copy) copy.addEventListener('click', async () => {
    const code = document.getElementById('group-code').textContent.trim();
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

// Local form validation only. Student 4 can attach submit listeners to the forms.
const confirmPassword = document.getElementById('confirm-password');
if (confirmPassword) {
    const password = document.getElementById('password');
    function validatePassword() {
        confirmPassword.setCustomValidity(password.value === confirmPassword.value ? '' : 'Passwords do not match.');
    }
    password.addEventListener('input', validatePassword);
    confirmPassword.addEventListener('input', validatePassword);
}
if (expenseForm) {
    // Validate the checkbox group before the submit event reaches API handlers.
    expenseForm.addEventListener('submit', event => {
        if (!expenseForm.querySelector('[name="participant_ids"]:checked')) {
            event.preventDefault();
            event.stopImmediatePropagation();
            document.getElementById('expense-error').textContent = 'Select at least one participant.';
        }
    });
}

// Preview fallback. API listeners on individual forms run first and must
// call preventDefault() synchronously. No fake success and no data is saved.
document.addEventListener('submit', event => {
    if (event.defaultPrevented) return;
    event.preventDefault();
    const feedback = document.getElementById(event.target.dataset.feedback);
    if (feedback) feedback.textContent = 'This form is ready for API integration. No data has been saved.';
});
