// Student 4: registration, login, logout and the "must be signed in" guard.
(function () {
    const page = document.body.dataset.page;
    const needsLogin = page === 'dashboard' || page === 'room';
    const isAuthPage = page === 'login' || page === 'register';

    // Pages without a token never even try to load protected data.
    if (needsLogin && !Token.get()) {
        window.location.replace('login.html');
        return;
    }
    if (isAuthPage && Token.get()) {
        window.location.replace('index.html');
        return;
    }

    // Pages call `await Auth.get()` to obtain the signed-in user. The backend checks the JWT;
    // an invalid one triggers a redirect inside api.js. A failed lookup is not cached,
    // so "Try again" on a page really asks the server again.
    window.Auth = {
        user: null,
        async get() {
            if (!this.user) {
                this.user = await API.me();
                document.querySelectorAll('[data-user-name]').forEach(n => { n.textContent = this.user.name; });
                document.querySelectorAll('[data-user-initial]').forEach(n => { n.textContent = UI.initial(this.user.name); });
            }
            return this.user;
        },
    };

    if (needsLogin) {
        Auth.get().catch(() => { /* each page shows its own error state */ });
        const logout = document.getElementById('logout');
        if (logout) logout.addEventListener('click', event => {
            event.preventDefault();
            Token.clear(); // the JWT is stateless; removing it ends the session
            window.location.replace('login.html');
        });
    }

    function showError(form, message) {
        document.getElementById(form.dataset.feedback).textContent = message;
    }

    const form = document.getElementById('auth-form');
    if (!form || !isAuthPage) return;

    if (page === 'login' && new URLSearchParams(location.search).has('expired')) {
        showError(form, 'Your session has expired. Please sign in again.');
    }

    form.addEventListener('submit', event => {
        event.preventDefault(); // must stay synchronous: ui.js checks defaultPrevented
        if (!form.reportValidity()) return;
        showError(form, '');
        const data = new FormData(form);
        const email = String(data.get('email')).trim();
        const password = String(data.get('password'));

        UI.withBusy(form, async () => {
            const button = form.querySelector('[type="submit"]');
            try {
                if (page === 'register') {
                    button.textContent = 'Creating account…';
                    await API.register(String(data.get('name')).trim(), email, password);
                }
                button.textContent = 'Signing in…';
                await API.login(email, password);
                window.location.replace('index.html');
            } catch (error) {
                if (page === 'register' && error.status === 0) {
                    showError(form, error.message);
                } else if (page === 'login' && error.status === 401) {
                    showError(form, 'Incorrect email or password.');
                } else if (page === 'register' && error.status === 409) {
                    showError(form, 'An account with this email already exists. Try signing in.');
                } else {
                    showError(form, error.message);
                }
            }
        });
    });
})();
