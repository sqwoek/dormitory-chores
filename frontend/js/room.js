// Student 4: room page. Chores list with filters, create / edit / delete (managers),
// complete (assignee only). Buttons are hidden by role for convenience only:
// the backend is what actually enforces permissions.
(function () {
    if (document.body.dataset.page !== 'room' || !window.Auth) return;
    const { el, icon, showState, toast, withBusy, formatDate, initial } = UI;

    const roomId = new URLSearchParams(location.search).get('id');
    const choreList = document.getElementById('chore-list');
    const choreForm = document.getElementById('chore-form');
    const deleteForm = document.getElementById('delete-form');

    let me = null;
    let room = null;
    let chores = [];
    let flashTimer;

    const isManager = () => room && room.role === 'manager';

    function showRoomError(message) {
        document.getElementById('room-error-text').textContent = message;
        document.getElementById('room-error').hidden = false;
        document.getElementById('room-content').hidden = true;
        document.getElementById('crumb-name').textContent = 'Unavailable';
    }

    // ---------- rendering ----------

    function choreRow(chore) {
        const assigned = chore.assignee_id !== null && chore.assignee_id !== undefined;
        const mine = assigned && chore.assignee_id === me.id;
        const who = assigned ? (mine ? 'You' : chore.assignee_name || 'Room member') : 'Unassigned';
        const meta = chore.is_completed
            ? `Done by ${who} · ${formatDate(chore.completed_at)}`
            : `${who} · Added ${formatDate(chore.created_at)}`;

        const actions = el('div', { class: 'actions' });
        if (mine && !chore.is_completed) {
            actions.append(el('button', { class: 'btn secondary small', type: 'button', 'data-complete': true, text: 'Mark as done' }));
        }
        if (isManager()) {
            actions.append(
                el('button', { class: 'icon-btn', type: 'button', 'data-edit': true, 'aria-label': 'Edit ' + chore.title, title: 'Edit chore' }, icon('edit')),
                el('button', { class: 'icon-btn delete', type: 'button', 'data-delete': true, 'aria-label': 'Delete ' + chore.title, title: 'Delete chore' }, icon('trash')));
        }

        return el('article', { class: 'expense-row chore-row' + (chore.is_completed ? ' chore-done' : ''), 'data-chore-id': chore.id },
            el('span', { class: 'expense-icon' }, icon(chore.is_completed ? 'check' : 'list')),
            el('div', { class: 'grow' },
                el('h3', { text: chore.title }),
                chore.description ? el('p', { class: 'small muted', text: chore.description }) : null,
                el('p', { class: 'meta', text: meta })),
            el('span', { class: 'pill' + (chore.is_completed ? '' : ' pill-open'), text: chore.is_completed ? 'Done' : 'Open' }),
            actions);
    }

    function visibleChores() {
        const filter = document.getElementById('chore-filter').value;
        const query = document.getElementById('chore-search').value.trim().toLowerCase();
        return chores.filter(chore => {
            if (filter === 'open' && chore.is_completed) return false;
            if (filter === 'done' && !chore.is_completed) return false;
            if (filter === 'mine' && chore.assignee_id !== me.id) return false;
            if (filter === 'unassigned' && chore.assignee_id !== null && chore.assignee_id !== undefined) return false;
            const text = `${chore.title} ${chore.description || ''} ${chore.assignee_name || ''}`.toLowerCase();
            return !query || text.includes(query);
        });
    }

    function renderChores() {
        const shown = visibleChores();
        choreList.replaceChildren(...shown.map(choreRow));

        const open = chores.filter(c => !c.is_completed);
        document.getElementById('stat-open').textContent = open.length;
        document.getElementById('stat-done').textContent = chores.length - open.length;
        document.getElementById('stat-mine').textContent = open.filter(c => c.assignee_id === me.id).length;

        const noMatch = document.querySelector('#chore-state [data-search-empty]');
        if (!chores.length) {
            showState('chore-state', 'empty', isManager()
                ? 'No chores yet. Add the first chore for this room.'
                : 'No chores yet. A room manager can add them.');
        } else {
            showState('chore-state', 'none');
            noMatch.hidden = shown.length > 0;
        }
    }

    function renderRoom() {
        document.title = `${room.name} | DormChores`;
        document.getElementById('crumb-name').textContent = room.name;
        document.getElementById('room-title').textContent = room.name;
        document.getElementById('room-code').textContent = room.join_code;
        document.getElementById('member-count').textContent =
            `${room.members.length} member${room.members.length === 1 ? '' : 's'}`;
        document.getElementById('room-role').textContent = isManager() ? 'You manage this room' : 'You are a member';
        document.getElementById('add-chore').hidden = !isManager();

        document.getElementById('member-list').replaceChildren(...room.members.map(member =>
            el('div', { class: 'member-row' },
                el('span', { class: 'avatar', 'aria-hidden': 'true', text: initial(member.name) }),
                el('div', { class: 'grow' },
                    el('strong', { text: member.name }),
                    el('p', { class: 'small muted', text: member.role === 'manager' ? 'Room manager' : 'Room member' })),
                member.user_id === me.id ? el('span', { class: 'pill', text: 'You' }) : null)));
    }

    // ---------- loading ----------

    async function loadChores() {
        showState('chore-state', 'loading');
        choreList.replaceChildren();
        try {
            chores = await API.listChores(roomId);
            renderChores();
        } catch (error) {
            chores = [];
            showState('chore-state', 'error', error.message);
        }
    }

    async function load() {
        document.getElementById('room-error').hidden = true;
        document.getElementById('room-content').hidden = false;
        showState('chore-state', 'loading');
        try {
            me = await Auth.get();
            if (!roomId) throw new ApiError(404, 'No room selected.');
            room = await API.getRoom(roomId);
            renderRoom();
            await loadChores();
        } catch (error) {
            if (error.status === 403 || error.status === 404) showRoomError('Room not found, or you are not a member of it.');
            else showState('chore-state', 'error', error.message);
        }
    }

    // After a change, reload from the server so the page always shows the database state.
    function flashSuccess(message) {
        toast(message);
        showState('chore-state', 'success', message);
        clearTimeout(flashTimer);
        flashTimer = setTimeout(renderChores, 2500);
    }

    // ---------- chore dialog (create + edit) ----------

    function openChore(chore) {
        choreForm.reset();
        choreForm.elements.chore_id.value = chore ? chore.id : '';
        document.getElementById('chore-dialog-title').textContent = chore ? 'Edit chore' : 'Add chore';
        document.getElementById('chore-error').textContent = '';

        const select = choreForm.elements.assignee_id;
        select.replaceChildren(el('option', { value: '', text: 'Unassigned' }),
            ...room.members.map(m => el('option', { value: m.user_id, text: m.name + (m.user_id === me.id ? ' (you)' : '') })));

        if (chore) {
            choreForm.elements.title.value = chore.title;
            choreForm.elements.description.value = chore.description || '';
            select.value = chore.assignee_id === null || chore.assignee_id === undefined ? '' : String(chore.assignee_id);
        }
        document.getElementById('chore-dialog').showModal();
    }

    document.getElementById('add-chore').addEventListener('click', () => openChore(null));

    choreForm.addEventListener('submit', event => {
        event.preventDefault();
        const title = choreForm.elements.title.value.trim();
        const errorBox = document.getElementById('chore-error');
        if (!title) { errorBox.textContent = 'Title cannot be empty.'; return; }
        if (!choreForm.reportValidity()) return;

        const payload = {
            title,
            description: choreForm.elements.description.value.trim() || null,
            assignee_id: choreForm.elements.assignee_id.value === '' ? null : Number(choreForm.elements.assignee_id.value),
        };
        const id = choreForm.elements.chore_id.value;
        errorBox.textContent = '';
        withBusy(choreForm, async () => {
            try {
                if (id) await API.updateChore(id, payload);
                else await API.createChore(roomId, payload);
                document.getElementById('chore-dialog').close();
                await loadChores();
                flashSuccess(id ? 'Chore updated.' : 'Chore added.');
            } catch (error) {
                errorBox.textContent = error.message;
            }
        });
    });

    // ---------- delete dialog ----------

    deleteForm.addEventListener('submit', event => {
        event.preventDefault();
        const errorBox = document.getElementById('delete-error');
        errorBox.textContent = '';
        withBusy(deleteForm, async () => {
            try {
                await API.deleteChore(deleteForm.elements.chore_id.value);
                document.getElementById('delete-dialog').close();
                await loadChores();
                flashSuccess('Chore deleted.');
            } catch (error) {
                errorBox.textContent = error.message;
            }
        });
    });

    // ---------- row actions: complete / edit / delete ----------

    choreList.addEventListener('click', async event => {
        const row = event.target.closest('[data-chore-id]');
        if (!row) return;
        const chore = chores.find(c => String(c.id) === row.dataset.choreId);
        if (!chore) return;

        if (event.target.closest('[data-edit]')) openChore(chore);
        if (event.target.closest('[data-delete]')) {
            deleteForm.elements.chore_id.value = chore.id;
            document.getElementById('delete-description').textContent = chore.title;
            document.getElementById('delete-error').textContent = '';
            document.getElementById('delete-dialog').showModal();
        }
        const complete = event.target.closest('[data-complete]');
        if (complete) {
            complete.disabled = true;
            try {
                await API.completeChore(chore.id);
                await loadChores();
                flashSuccess('Chore marked as done.');
            } catch (error) {
                complete.disabled = false;
                toast(error.message, true);
                await loadChores(); // the server may know something newer (e.g. already completed)
            }
        }
    });

    document.getElementById('chore-filter').addEventListener('change', () => { if (me) renderChores(); });
    document.getElementById('chore-search').addEventListener('input', () => { if (me && chores.length) renderChores(); });
    document.querySelector('#chore-state [data-retry]').addEventListener('click', () => (room ? loadChores() : load()));
    document.getElementById('room-retry').addEventListener('click', load);

    load();
})();
