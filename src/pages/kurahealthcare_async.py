from playwright.async_api import Page

class KuraHealth:
    def __init__(self,page:Page):
        self.url = 'https://katalon-demo-cura.herokuapp.com/'
        self.page = page
        self.username = page.locator("//input[@id='txt-username']")
        self.password = page.locator("//input[@id='txt-password']")

    async def goto_homepage(self):
        await self.page.goto(self.url)

    async def goto_profile(self):
        await self.page.goto('https://katalon-demo-cura.herokuapp.com/profile.php#login')
