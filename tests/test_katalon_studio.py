import pytest
from playwright.sync_api import Page as syncpage
from pages.kurahealthcare_sync import KuraHealth as KHsync


def test_kurahome(page:syncpage):
    kura = KHsync(page)
    kura.goto_homepage()
    page.wait_for_load_state('networkidle')
    assert page.url == kura.url

