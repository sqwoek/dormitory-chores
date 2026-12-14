"""Browser integration check for the DormChores frontend.

Runs the real pages in Chromium against an API at http://localhost:8000 (the mock
in integration/mock_api.py, or the real backend started with an EMPTY database;
the /__reset and /__fail helpers exist only in the mock).

    pip install playwright && playwright install chromium
    python integration/mock_api.py &                       # API on :8000
    python -m http.server 5500 --directory frontend &      # pages on :5500
    python integration/smoke_test.py
"""
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

SITE = "http://localhost:5500"
API = "http://localhost:8000"
SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("integration/screenshots")
SHOTS.mkdir(parents=True, exist_ok=True)
PASSWORD = "secret-pass-1"
results = []


def mock(path):
    urllib.request.urlopen(urllib.request.Request(API + path, method="POST"))


def check(name, fn):
    try:
        fn()
        results.append((True, name))
        print("PASS", name)
    except Exception as error:  # noqa: BLE001
        results.append((False, name))
        print("FAIL", name, "->", str(error).splitlines()[0][:200])


def register(page, name, email):
    page.goto(f"{SITE}/register.html")
    page.fill("#name", name)
    page.fill("#email", email)
    page.fill("#password", PASSWORD)
    page.fill("#confirm-password", PASSWORD)
    page.click("button[type=submit]")
    page.wait_for_url("**/index.html")


def login(page, email, password=PASSWORD):
    page.goto(f"{SITE}/login.html")
    page.fill("#email", email)
    page.fill("#password", password)
    page.click("button[type=submit]")


mock("/__reset")
with sync_playwright() as p:
    browser = p.chromium.launch()
    alice_ctx, bob_ctx, carol_ctx = (browser.new_context(viewport={"width": 1100, "height": 800}) for _ in range(3))
    alice, bob, carol = alice_ctx.new_page(), bob_ctx.new_page(), carol_ctx.new_page()
    dialogs = []
    for page in (alice, bob, carol):
        page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))

    # ---------- authentication ----------
    def guard():
        alice.goto(f"{SITE}/index.html")
        alice.wait_for_url("**/login.html")
    check("protected page redirects to login without a token", guard)

    def mismatch():
        alice.goto(f"{SITE}/register.html")
        alice.fill("#name", "Alice")
        alice.fill("#email", "alice@example.com")
        alice.fill("#password", PASSWORD)
        alice.fill("#confirm-password", "different-pass")
        alice.click("button[type=submit]")
        assert "register.html" in alice.url
        assert alice.evaluate("document.getElementById('confirm-password').validationMessage") == "Passwords do not match."
    check("register blocks mismatching passwords (no request sent)", mismatch)

    def short_password():
        alice.fill("#password", "short")
        alice.fill("#confirm-password", "short")
        alice.click("button[type=submit]")
        assert "register.html" in alice.url
    check("register blocks too-short password", short_password)

    def register_ok():
        register(alice, "Alice", "alice@example.com")
        expect(alice.locator("[data-user-name]")).to_have_text("Alice")
    check("successful registration signs the user in", register_ok)

    def duplicate_email():
        mock_ctx = browser.new_context()
        page = mock_ctx.new_page()
        page.goto(f"{SITE}/register.html")
        page.fill("#name", "Alice 2")
        page.fill("#email", "alice@example.com")
        page.fill("#password", PASSWORD)
        page.fill("#confirm-password", PASSWORD)
        page.click("button[type=submit]")
        expect(page.locator("#auth-error")).to_contain_text("already exists")
        mock_ctx.close()
    check("duplicate email shows a clear message", duplicate_email)

    def wrong_password():
        ctx = browser.new_context()
        page = ctx.new_page()
        login(page, "alice@example.com", "wrong-password")
        expect(page.locator("#auth-error")).to_have_text("Incorrect email or password.")
        assert "login.html" in page.url
        ctx.close()
    check("wrong password shows an error and stays on login", wrong_password)

    # ---------- rooms ----------
    def empty_dashboard():
        expect(alice.locator("#room-state [data-state=empty]")).to_be_visible()
        expect(alice.locator("#room-state [data-state=loading]")).to_be_hidden()
        alice.screenshot(path=str(SHOTS / "01-dashboard-empty.png"))
    check("dashboard shows the empty state for a new user", empty_dashboard)

    def create_room():
        alice.click("text=Create room")
        alice.fill("#room-name", "Room 101")
        alice.click("#create-form button[type=submit]")
        expect(alice.locator("#room-list .group-card")).to_have_count(1)
        expect(alice.locator("#room-list .group-card h3")).to_have_text("Room 101")
        expect(alice.locator("#stat-managed")).to_have_text("1")
        expect(alice.locator("#toast")).to_have_text("Room created.")
    check("create room: card appears, creator is manager", create_room)

    def blank_room_name():
        alice.click("text=Create room")
        alice.fill("#room-name", "   ")
        alice.click("#create-form button[type=submit]")
        expect(alice.locator("#create-error")).not_to_be_empty()
        alice.keyboard.press("Escape")
        expect(alice.locator("#room-list .group-card")).to_have_count(1)
    check("blank room name is rejected by the API and explained", blank_room_name)

    def persists_after_reload():
        alice.reload()
        expect(alice.locator("#room-list .group-card h3")).to_have_text("Room 101")
    check("room persists after page reload", persists_after_reload)

    def open_room():
        alice.click("#room-list .group-card")
        alice.wait_for_url("**/room.html?id=1")
        expect(alice.locator("#room-title")).to_have_text("Room 101")
        expect(alice.locator("#chore-state [data-state=empty]")).to_be_visible()
        expect(alice.locator("#add-chore")).to_be_visible()
    check("room page: title, empty chores state, manager sees Add chore", open_room)

    code = {}

    def read_code():
        code["value"] = alice.locator("#room-code").inner_text()
        assert len(code["value"]) == 8
    check("room page shows the invite code", read_code)

    # ---------- chores (manager) ----------
    xss = "<img src=x onerror=window.__xss=1>"

    def create_chore_xss():
        alice.click("#add-chore")
        alice.fill("#chore-title", xss)
        alice.fill("#chore-description", "<b>bold?</b>")
        alice.select_option("#chore-assignee", label="Alice (you)")
        alice.click("#chore-form button[type=submit]")
        expect(alice.locator("#chore-list .chore-row")).to_have_count(1)
        expect(alice.locator("#chore-list h3")).to_have_text(xss)
        assert alice.evaluate("window.__xss") is None
        assert alice.locator("#chore-list b").count() == 0
        expect(alice.locator("#stat-open")).to_have_text("1")
    check("create chore; HTML in title/description is shown as text, not executed", create_chore_xss)

    def blank_title():
        alice.click("#add-chore")
        alice.fill("#chore-title", "   ")
        alice.click("#chore-form button[type=submit]")
        expect(alice.locator("#chore-error")).to_have_text("Title cannot be empty.")
        alice.keyboard.press("Escape")
    check("blank chore title is rejected", blank_title)

    def chore_persists():
        alice.reload()
        expect(alice.locator("#chore-list .chore-row")).to_have_count(1)
        expect(alice.locator("#chore-list h3")).to_have_text(xss)
    check("chore persists after reload (data comes from the API)", chore_persists)

    def edit_chore():
        alice.click("#chore-list [data-edit]")
        expect(alice.locator("#chore-dialog-title")).to_have_text("Edit chore")
        alice.fill("#chore-title", "Wash the floor")
        alice.click("#chore-form button[type=submit]")
        expect(alice.locator("#chore-list h3")).to_have_text("Wash the floor")
    check("edit chore", edit_chore)

    # ---------- second user joins ----------
    def bob_joins():
        register(bob, "Bob", "bob@example.com")
        bob.click("text=Join room")
        bob.fill("#invite-code", code["value"].lower())  # lower case on purpose
        bob.click("#join-form button[type=submit]")
        expect(bob.locator("#room-list .group-card")).to_have_count(1)
        expect(bob.locator("#room-list .group-card strong")).to_have_text("Member")
    check("second user joins by code (case-insensitive) as member", bob_joins)

    def bad_code():
        bob.click("text=Join room")
        bob.fill("#invite-code", "ZZZZZZZZ")
        bob.click("#join-form button[type=submit]")
        expect(bob.locator("#join-error")).to_have_text("No room with this invite code")
        bob.keyboard.press("Escape")
    check("unknown invite code shows the backend message", bad_code)

    def duplicate_join():
        bob.click("text=Join room")
        bob.fill("#invite-code", code["value"])
        bob.click("#join-form button[type=submit]")
        expect(bob.locator("#join-error")).to_contain_text("already a member")
        bob.keyboard.press("Escape")
    check("joining the same room twice is rejected", duplicate_join)

    def member_view():
        bob.click("#room-list .group-card")
        expect(bob.locator("#chore-list .chore-row")).to_have_count(1)
        expect(bob.locator("#add-chore")).to_be_hidden()
        expect(bob.locator("#chore-list [data-edit], #chore-list [data-delete], #chore-list [data-complete]")).to_have_count(0)
        bob.click("#tab-members")
        expect(bob.locator("#member-list .member-row")).to_have_count(2)
        bob.click("#tab-chores")
    check("member sees chores but no manager actions or complete button", member_view)

    def assign_to_bob():
        alice.reload()
        alice.click("#chore-list [data-edit]")
        alice.select_option("#chore-assignee", label="Bob")
        alice.click("#chore-form button[type=submit]")
        expect(alice.locator("#chore-list .meta")).to_contain_text("Bob")
        alice.screenshot(path=str(SHOTS / "02-room-manager.png"))
    check("manager assigns chore to a member", assign_to_bob)

    def manager_cannot_complete_others():
        expect(alice.locator("#chore-list [data-complete]")).to_have_count(0)
        status = alice.evaluate("""async () => { try { await API.completeChore(1); return 'ok'; }
            catch (e) { return e.status + ':' + e.message; } }""")
        assert status.startswith("403:"), status
    check("complete by non-assignee is rejected with 403 (even for the manager)", manager_cannot_complete_others)

    def member_cannot_manage():
        status = bob.evaluate("""async () => { const out = [];
            for (const run of [() => API.createChore(1, {title: 'x'}), () => API.updateChore(1, {title: 'y'}), () => API.deleteChore(1)]) {
              try { await run(); out.push('ok'); } catch (e) { out.push(e.status); } }
            return out.join(','); }""")
        assert status == "403,403,403", status
    check("member create/update/delete rejected with 403", member_cannot_manage)

    def bob_completes():
        bob.reload()
        expect(bob.locator("#stat-mine")).to_have_text("1")
        bob.click("#chore-list [data-complete]")
        expect(bob.locator("#chore-list .chore-row.chore-done")).to_have_count(1)
        expect(bob.locator("#stat-done")).to_have_text("1")
        expect(bob.locator("#stat-open")).to_have_text("0")
        expect(bob.locator("#chore-state [data-state=success]")).to_be_visible()
        bob.screenshot(path=str(SHOTS / "03-room-member-done.png"))
    check("assignee completes the chore; counters and success state update", bob_completes)

    def complete_twice():
        msg = bob.evaluate("""async () => { try { await API.completeChore(1); return 'ok'; }
            catch (e) { return e.status + ':' + e.message; } }""")
        assert msg.startswith("409:"), msg
    check("completing twice is rejected with 409", complete_twice)

    def filters():
        alice.reload()
        alice.click("text=Add chore")
        alice.fill("#chore-title", "Take out trash")
        alice.click("#chore-form button[type=submit]")
        expect(alice.locator("#chore-list .chore-row")).to_have_count(2)
        alice.select_option("#chore-filter", "done")
        expect(alice.locator("#chore-list .chore-row")).to_have_count(1)
        alice.select_option("#chore-filter", "unassigned")
        expect(alice.locator("#chore-list h3")).to_have_text("Take out trash")
        alice.select_option("#chore-filter", "mine")
        expect(alice.locator("#chore-list .chore-row")).to_have_count(0)
        expect(alice.locator("#chore-state [data-search-empty]")).to_be_visible()
        alice.select_option("#chore-filter", "all")
        alice.fill("#chore-search", "trash")
        expect(alice.locator("#chore-list .chore-row")).to_have_count(1)
        alice.fill("#chore-search", "")
    check("status/assignee filters and search work, with a 'no matches' state", filters)

    def delete_chore():
        alice.locator("#chore-list .chore-row", has_text="Take out trash").locator("[data-delete]").click()
        expect(alice.locator("#delete-description")).to_have_text("Take out trash")
        alice.click("#confirm-delete")
        expect(alice.locator("#chore-list .chore-row")).to_have_count(1)
        alice.reload()
        expect(alice.locator("#chore-list .chore-row")).to_have_count(1)
    check("delete chore with confirmation; stays deleted after reload", delete_chore)

    # ---------- cross-room access ----------
    def cross_room():
        register(carol, "Carol", "carol@example.com")
        carol.goto(f"{SITE}/room.html?id=1")
        expect(carol.locator("#room-error")).to_be_visible()
        expect(carol.locator("#room-content")).to_be_hidden()
        status = carol.evaluate("""async () => { const out = [];
            for (const run of [() => API.listChores(1), () => API.createChore(1, {title: 'hack'}), () => API.deleteChore(1)]) {
              try { await run(); out.push('ok'); } catch (e) { out.push(e.status); } }
            return out.join(','); }""")
        assert status == "404,404,404", status
        carol.screenshot(path=str(SHOTS / "04-room-not-member.png"))
    check("user outside the room cannot open or change it", cross_room)

    # ---------- errors ----------
    def server_error_and_retry():
        mock("/__fail/2")  # /users/me and the first retry-able call fail
        alice.goto(f"{SITE}/index.html")
        err = alice.locator("#room-state [data-state=error]")
        expect(err).to_be_visible()
        text = err.inner_text()
        assert "Traceback" not in text and "secret" not in text, text
        mock("/__fail/0")
        alice.click("#room-state [data-retry]")
        expect(alice.locator("#room-list .group-card")).to_have_count(1)
        expect(err).to_be_hidden()
    check("500 shows a safe error state; 'Try again' recovers", server_error_and_retry)

    def network_down():
        alice.route("**/rooms", lambda route: route.abort())
        alice.reload()
        expect(alice.locator("#room-state [data-state=error]")).to_contain_text("Cannot reach the server")
        alice.unroute("**/rooms")
        alice.screenshot(path=str(SHOTS / "05-error-state.png"))
    check("unreachable server shows a connection error", network_down)

    def loading_state():
        alice.route("**/rooms", lambda route: (alice.wait_for_timeout(1200), route.continue_()))
        alice.reload()
        expect(alice.locator("#room-state [data-state=loading]")).to_be_visible()
        expect(alice.locator("#room-list .group-card")).to_have_count(1)
        expect(alice.locator("#room-state [data-state=loading]")).to_be_hidden()
        alice.unroute("**/rooms")
    check("loading indicator shows while waiting, then disappears", loading_state)

    # ---------- session ----------
    def invalid_token():
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(f"{SITE}/login.html")
        page.evaluate("localStorage.setItem('dormchores_token', 'forged.token.value')")
        page.goto(f"{SITE}/index.html")
        page.wait_for_url("**/login.html?expired=1")
        expect(page.locator("#auth-error")).to_contain_text("expired")
        assert page.evaluate("localStorage.getItem('dormchores_token')") is None
        ctx.close()
    check("invalid/forged token is rejected and cleared (401 → login)", invalid_token)

    def logout():
        alice.goto(f"{SITE}/index.html")
        alice.click("#logout")
        alice.wait_for_url("**/login.html")
        assert alice.evaluate("localStorage.getItem('dormchores_token')") is None
        alice.goto(f"{SITE}/room.html?id=1")
        alice.wait_for_url("**/login.html")
    check("logout clears the token; protected pages redirect afterwards", logout)

    def login_ok():
        login(alice, "alice@example.com")
        alice.wait_for_url("**/index.html")
        expect(alice.locator("#room-list .group-card")).to_have_count(1)
    check("successful login shows the user's rooms", login_ok)

    # ---------- responsive ----------
    def mobile():
        ctx = browser.new_context(viewport={"width": 375, "height": 800})
        page = ctx.new_page()
        login(page, "alice@example.com")
        page.wait_for_url("**/index.html")
        page.goto(f"{SITE}/room.html?id=1")
        expect(page.locator("#chore-list .chore-row")).to_have_count(1)
        overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert overflow <= 0, f"horizontal overflow {overflow}px"
        page.screenshot(path=str(SHOTS / "06-room-mobile.png"))
        ctx.close()
    check("room page has no horizontal overflow at 375px", mobile)

    browser.close()

failed = [name for ok, name in results if not ok]
print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
sys.exit(1 if failed else 0)
