from playwright.sync_api import Page

class KuraHealth:
    def __init__(self,page:Page):
        self.url = 'https://katalon-demo-cura.herokuapp.com/'
        self.page = page
        self.username = page.locator("//input[@id='txt-username']")
        self.password = page.locator("//input[@id='txt-password']")

    def goto_homepage(self):
        self.page.goto(self.url)

    def goto_profilepage(self):
        self.page.goto('https://katalon-demo-cura.herokuapp.com/profile.php#login')

    