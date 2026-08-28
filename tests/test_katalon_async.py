import pytest
from playwright.async_api import Page as asyncpage
from pages.kurahealthcare_async import KuraHealth as KHasync

@pytest.mark.asyncio(loop_scope='session')
async def test_async_kurahome(async_page:asyncpage):
    kura = KHasync(async_page)
    await kura.goto_homepage()
    await async_page.wait_for_load_state('networkidle')
    assert async_page.url == kura.url