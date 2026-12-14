// Student 4: all communication with the FastAPI backend lives in this file.
// Endpoints follow docs/API_CONTRACT.md. If the backend differs, change it here only.
(function () {
    const TOKEN_KEY = 'dormchores_token';

    // The JWT is the only thing kept in the browser. All data comes from the API.
    const Token = {
        get() {
            try { return localStorage.getItem(TOKEN_KEY); } catch { return null; }
        },
        set(value) {
            try { localStorage.setItem(TOKEN_KEY, value); } catch { /* storage blocked */ }
        },
        clear() {
            try { localStorage.removeItem(TOKEN_KEY); } catch { /* storage blocked */ }
        },
    };

    class ApiError extends Error {
        constructor(status, message) {
            super(message);
            this.status = status; // 0 means the server could not be reached
        }
    }

    // Turns FastAPI's {"detail": ...} into one short, readable sentence.
    function readableDetail(detail) {
        if (typeof detail === 'string') return detail;
        if (Array.isArray(detail) && detail.length) {
            return detail.map(item => {
                const field = Array.isArray(item.loc) ? item.loc[item.loc.length - 1] : '';
                const text = String(item.msg || 'Invalid value').replace(/^Value error, /, '');
                return field && field !== 'body' ? `${field}: ${text}` : text;
            }).join('. ');
        }
        return '';
    }

    const FALLBACK_MESSAGES = {
        400: 'The request was not valid.',
        401: 'Your session has expired. Please sign in again.',
        403: 'You do not have permission to do this.',
        404: 'The requested item was not found.',
        409: 'This conflicts with existing data.',
        422: 'Please check the entered values.',
    };

    async function request(method, path, body, { auth = true } = {}) {
        const headers = { Accept: 'application/json' };
        if (body !== undefined) headers['Content-Type'] = 'application/json';
        if (auth && Token.get()) headers.Authorization = 'Bearer ' + Token.get();

        let response;
        try {
            response = await fetch(window.APP_CONFIG.API_BASE_URL + path, {
                method,
                headers,
                body: body === undefined ? undefined : JSON.stringify(body),
            });
        } catch {
            throw new ApiError(0, 'Cannot reach the server. Check your connection and that the backend is running.');
        }

        if (response.status === 204) return null;

        let data = null;
        try { data = await response.json(); } catch { /* empty or non-JSON body */ }

        if (!response.ok) {
            // Never show raw server output: only the readable "detail" or a fixed message.
            const message = readableDetail(data && data.detail)
                || FALLBACK_MESSAGES[response.status]
                || (response.status >= 500 ? 'Something went wrong on the server. Please try again later.' : 'The request failed.');
            // An invalid token on a protected request means the session is over.
            // Login/register use auth:false, so their 401 is just "wrong password".
            if (response.status === 401 && auth) {
                Token.clear();
                if (!document.body.matches('[data-page="login"], [data-page="register"]')) {
                    window.location.replace('login.html?expired=1');
                }
            }
            throw new ApiError(response.status, message);
        }
        return data;
    }

    const API = {
        // Authentication
        register: (name, email, password) => request('POST', '/auth/register', { name, email, password }, { auth: false }),
        login: async (email, password) => {
            const data = await request('POST', '/auth/login', { email, password }, { auth: false });
            Token.set(data.access_token);
        },
        me: () => request('GET', '/users/me'),

        // Rooms
        listRooms: () => request('GET', '/rooms'),
        createRoom: name => request('POST', '/rooms', { name }),
        joinRoom: joinCode => request('POST', '/rooms/join', { join_code: joinCode }),
        getRoom: id => request('GET', `/rooms/${encodeURIComponent(id)}`),

        // Chores
        listChores: roomId => request('GET', `/rooms/${encodeURIComponent(roomId)}/chores`),
        createChore: (roomId, chore) => request('POST', `/rooms/${encodeURIComponent(roomId)}/chores`, chore),
        updateChore: (id, changes) => request('PATCH', `/chores/${encodeURIComponent(id)}`, changes),
        deleteChore: id => request('DELETE', `/chores/${encodeURIComponent(id)}`),
        completeChore: id => request('POST', `/chores/${encodeURIComponent(id)}/complete`),
    };

    window.Token = Token;
    window.ApiError = ApiError;
    window.API = API;
})();
