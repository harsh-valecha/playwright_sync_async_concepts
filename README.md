# Playwright Practice - Sync & Async Pytest Setup

Project to practice Playwright with Pytest, demonstrating how to run **both sync and async tests** correctly in the same repo (with `pytest-playwright` + `pytest-asyncio`).

## Project Structure

```
playwright_practice/
├── conftest.py                          # sync (pytest-playwright) + custom async fixtures
├── pytest.ini                           # pytest + asyncio loop scope config
├── pyproject.toml                       # dependencies: pytest-asyncio, pytest-playwright, pytest-html
├── src/pages/
│   ├── kurahealthcare_sync.py           # sync Page Object (playwright.sync_api)
│   └── kurahealthcare_async.py          # async Page Object (playwright.async_api)
├── tests/
│   ├── test_katalon_studio.py           # sync tests -> uses `page` fixture
│   └── test_katalon_async.py            # async tests -> uses `async_page` fixture
└── reports/report.html                  # html report (via --html)
```

## Key Concept: Why This Setup Is Needed

`pytest-playwright` (`0.9.0`) **only provides sync fixtures**: `playwright`, `browser`, `context`, `page` from `playwright.sync_api` (`playwright.sync_api.sync_playwright().start()` at `conftest.py`/`pytest_playwright.py:284,419`). There is **no async `page` fixture** out of the box.

- Type hinting `page: async_api.Page` does **NOT** make the fixture async. Runtime object is still `sync_api.Page`. `await page.goto()` would then fail with `TypeError: object 'NoneType' can't be used in 'await'`.
- An alternative package `pytest-playwright-asyncio` exists but is **incompatible** with `pytest-playwright` (`pytest_playwright.py:440` raises `RuntimeError` if both installed). Don't install both.
- Solution: keep sync fixtures from `pytest-playwright` for sync tests, and define **custom async fixtures with different names** (`async_playwright_instance`, `async_browser`, `async_context`, `async_page`) using `playwright.async_api.async_playwright` in `conftest.py`.

## Setup

```bash
uv sync
uv run playwright install chromium  # or: chromium, firefox, webkit
# ensure src is importable (if `from pages...` fails, add `pythonpath = src` to pytest.ini)
```

`pyproject.toml:10-14`:

```toml
dependencies = [
    "pytest-asyncio>=1.4.0",
    "pytest-html>=4.2.0",
    "pytest-playwright>=0.9.0",
]
requires-python = ">=3.14"
```

## Config Explained

### `pytest.ini:1-4`

```ini
[pytest]
addopts = --html=reports/report.html --self-contained-html
asyncio_default_fixture_loop_scope = session
asyncio_default_test_loop_scope = session
```

- `asyncio_default_*_loop_scope = session` means async fixtures/tests share a **session-scoped event loop** (`asyncio.Runner`). This must **match** the `loop_scope='session'` on async fixtures and `@pytest.mark.asyncio(loop_scope='session')` on tests. Mismatch causes `ScopeMismatch` or `Runner.run() cannot be called from a running event loop`.
- If you prefer isolation, change both to `function` (default in `pytest-asyncio>=0.21`) - then update `conftest.py` fixtures to `loop_scope='function'` and remove `loop_scope` from marker. `function` scope is safer when mixing heavy sync+async, `session` is faster (one browser per session).

### `conftest.py:1-30`

```python
import pytest
import pytest_asyncio
from playwright.async_api import async_playwright

# Optional: override launch args for headed mode
@pytest.fixture(scope='session')
def browser_type_launch_args(browser_type_launch_args):
     return {**browser_type_launch_args,"headless":False}

@pytest_asyncio.fixture(scope='session',loop_scope='session')
async def async_playwright_instance():
    async with async_playwright() as p:
        yield p

@pytest_asyncio.fixture(scope='session',loop_scope='session')
async def async_browser(async_playwright_instance):
        browser = await async_playwright_instance.chromium.launch(headless=False)
        yield browser
        await browser.close()

@pytest_asyncio.fixture(scope='function',loop_scope='session')
async def async_context(async_browser):
     context = await async_browser.new_context()
     yield context
     await context.close()

@pytest_asyncio.fixture(scope='function',loop_scope='session')
async def async_page(async_context):
     page = await async_context.new_page()
     yield page
     await page.close()
```

- Sync fixtures (`page`, `browser`, `context`, `playwright`) are **auto-provided** by `pytest-playwright` - no code needed.
- Async fixtures must use `pytest_asyncio.fixture` (not `pytest.fixture`) with `loop_scope` matching `pytest.ini`.
- Scopes: `session` for `playwright`/`browser` (reuse browser), `function` for `context`/`page` (isolated page per test). All async fixtures share `loop_scope='session'` to align with `pytest.ini`.

## Page Objects

### Sync `src/pages/kurahealthcare_sync.py:1-11`

```python
from playwright.sync_api import Page
class KuraHealth:
    def __init__(self,page:Page): ...
    def goto_homepage(self):
        self.page.goto(self.url)  # blocking
```

### Async `src/pages/kurahealthcare_async.py:1-11`

```python
from playwright.async_api import Page
class KuraHealth:
    def __init__(self,page:Page): ...
    async def goto_homepage(self):
        await self.page.goto(self.url)  # awaitable
```

Keep them in separate modules to avoid mixing `sync_api`/`async_api` imports.

## Writing Tests

### Sync `tests/test_katalon_studio.py:6-10`

```python
from playwright.sync_api import Page as syncpage
from pages.kurahealthcare_sync import KuraHealth as KHsync

def test_kurahome(page:syncpage):  # `page` is sync fixture from pytest-playwright
    kura = KHsync(page)
    kura.goto_homepage()
    page.wait_for_load_state('networkidle')
    assert page.url == kura.url
```

- No `@pytest.mark.asyncio`, no `async`/`await`.
- Use `page` fixture name exactly.

### Async `tests/test_katalon_async.py:5-10`

```python
import pytest
from playwright.async_api import Page as asyncpage
from pages.kurahealthcare_async import KuraHealth as KHasync

@pytest.mark.asyncio(loop_scope='session')  # required, loop_scope must match pytest.ini + conftest
async def test_async_kurahome(async_page:asyncpage):  # NOTE: `async_page`, not `page`
    kura = KHasync(async_page)
    await kura.goto_homepage()
    await async_page.wait_for_load_state('networkidle')
    assert async_page.url == kura.url
```

- Must be `async def` + `@pytest.mark.asyncio(loop_scope='session')`.
- Must inject `async_page` (or `async_context`), **not** `page`.
- `await` every Playwright call (`goto`, `click`, `fill`, `wait_for_load_state`, etc.).
- Type hint `asyncpage` is for editor only - fixture name controls runtime.

### Can Sync & Async Be in Same File?

Yes, but **different fixture names required**. Example `tests/test_combined.py`:

```python
def test_sync_example(page): ...  # sync

@pytest.mark.asyncio(loop_scope='session')
async def test_async_example(async_page): ...  # async, needs await
```

Separation into `test_*.py` vs `test_*_async.py` is clearer (current repo style).

## Running Tests

```bash
uv run pytest -v                          # all (sync + async)
uv run pytest tests/test_katalon_studio.py -v   # sync only
uv run pytest tests/test_katalon_async.py -v    # async only
uv run pytest -k test_async_kurahome -s --headed --browser chromium
uv run pytest --browser chromium --browser firefox  # multi-browser
uv run pytest --html=reports/report.html --self-contained-html  # report already via pytest.ini addopts
```

Check fixtures: `uv run pytest --setup-show -v`

## Common Mistakes & Fixes

| Mistake                                                   | Error                                                                                                                                              | Fix                                                                         |
| --------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| `async def test_x(page: async_api.Page)` with sync `page` | `RuntimeError: Runner.run() cannot be called from a running event loop` + `coroutine was never awaited` / `RuntimeWarning: ... shutdown_asyncgens` | Use `async_page` + custom async fixtures in `conftest.py`                   |
| Type hint alone                                           | `TypeError: object SyncPage can't be used in 'await'` / `NoneType can't be used in await`                                                          | Fixture name matters, not hint                                              |
| `pytest.ini` session vs function mismatch                 | `ScopeMismatch: ... requested ... asyncio`                                                                                                         | Align `pytest.ini` + `conftest.py` + `@pytest.mark.asyncio(loop_scope=...)` |
| Missing `@pytest.mark.asyncio`                            | `Failed: async def functions are not natively supported`                                                                                           | Add marker (or set `asyncio_mode = auto` in `pytest.ini`)                   |
| Missing `await` in async test/POM                         | `RuntimeWarning: coroutine was never awaited`, locator not acting                                                                                  | `await page.goto()`, `await page.click()` etc.                              |
| Same fixture name for both                                | Pytest resolves one (sync), async test gets wrong type                                                                                             | Use `page` for sync, `async_page` for async                                 |
| `from pages...` ImportError                               | `ModuleNotFoundError: No module named 'pages'`                                                                                                     | Add `pythonpath = src` to `pytest.ini` or use `from src.pages...`           |

## Troubleshooting

- **Timeout `Page.goto: Timeout 30000ms`:** App slow. Add `await page.wait_for_load_state('networkidle')` / increase `page.goto(url, timeout=60000)` or `expect(page).to_have_url(...)`.
- **Event loop closed / async generator cleanup warning:** Don't close loop manually, ensure `loop_scope` consistency, upgrade `pytest-asyncio>=1.4.0`.
- **Headed vs headless:** `browser_type_launch_args` in `conftest.py:5-7` forces headed; remove for CI headless.

## References

- `pytest-playwright` docs: https://playwright.dev/python/docs/test-runners (sync only)
- `pytest-asyncio` loop scopes: https://pytest-asyncio.readthedocs.io/en/stable/

## Pytest Concepts for Sync and Async setups

See above setup - existing header preserved for searchability.
