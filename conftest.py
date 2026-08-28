import pytest
import pytest_asyncio
from playwright.async_api import async_playwright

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
