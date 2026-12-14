// Student 4: "My rooms" page. Shows rooms of the signed-in user, creates and joins rooms.
(function () {
    if (document.body.dataset.page !== 'dashboard' || !window.Auth) return;
    const { el, icon, showState, toast, withBusy } = UI;

    const list = document.getElementById('room-list');
    let rooms = [];

    function roomCard(room) {
        return el('a', { class: 'group-card', href: 'room.html?id=' + encodeURIComponent(room.id), 'data-room-id': room.id },
            el('div', { class: 'row' },
                el('span', { class: 'group-icon' }, icon('home')),
                icon('arrow-right')),
            el('h3', { text: room.name }),
            el('p', { class: 'small muted', text: `${room.member_count} member${room.member_count === 1 ? '' : 's'}` }),
            el('div', { class: 'group-bottom' },
                el('span', { class: 'small muted', text: 'Your role' }),
                el('strong', { text: room.role === 'manager' ? 'Manager' : 'Member' })));
    }

    function applySearch() {
        const query = document.getElementById('room-search').value.trim().toLowerCase();
        let matches = 0;
        for (const card of list.children) {
            card.hidden = !card.textContent.toLowerCase().includes(query);
            if (!card.hidden) matches++;
        }
        document.querySelector('#room-state [data-search-empty]').hidden = !query || !rooms.length || matches > 0;
    }

    function render() {
        list.replaceChildren(...rooms.map(roomCard));
        const managed = rooms.filter(r => r.role === 'manager').length;
        document.getElementById('room-count').textContent = `(${rooms.length})`;
        document.getElementById('stat-rooms').textContent = rooms.length;
        document.getElementById('stat-managed').textContent = managed;
        document.getElementById('stat-member').textContent = rooms.length - managed;
        showState('room-state', rooms.length ? 'none' : 'empty');
        applySearch();
    }

    async function load() {
        showState('room-state', 'loading');
        list.replaceChildren();
        try {
            await Auth.get();
            rooms = await API.listRooms();
            render();
        } catch (error) {
            rooms = [];
            showState('room-state', 'error', error.message);
        }
    }

    document.getElementById('room-search').addEventListener('input', applySearch);
    document.querySelector('#room-state [data-retry]').addEventListener('click', load);

    function setupForm(formId, send, successText) {
        const form = document.getElementById(formId);
        form.addEventListener('submit', event => {
            event.preventDefault();
            if (!form.reportValidity()) return;
            const feedback = document.getElementById(form.dataset.feedback);
            feedback.textContent = '';
            withBusy(form, async () => {
                try {
                    await send(new FormData(form));
                    form.reset();
                    form.closest('dialog').close();
                    toast(successText);
                    await load();
                } catch (error) {
                    feedback.textContent = error.message;
                }
            });
        });
    }

    setupForm('create-form', data => API.createRoom(String(data.get('name')).trim()), 'Room created.');
    setupForm('join-form', data => API.joinRoom(String(data.get('code')).trim().toUpperCase()), 'You joined the room.');

    load();
})();
