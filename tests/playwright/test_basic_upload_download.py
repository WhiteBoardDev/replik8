import filecmp
import re
from playwright.sync_api import Playwright, sync_playwright, expect


def test_upload_and_download(playwright: Playwright) -> None:
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context(http_credentials={"username":"root","password":"123456789012345abc"})
    page = context.new_page()
    page.goto("http://localhost:8080/")
    page.get_by_role("link", name="Add Torrent").click()

    
    # Add first
    page.locator('input[type="file"]').set_input_files("tests/tracker/single_file_bep_v2.torrent")
    page.get_by_role("textbox", name="Path to place in registry").dblclick()
    page.get_by_role("textbox", name="Path to place in registry").fill("/single file test")
    page.get_by_role("textbox", name="Description").click()
    page.get_by_role("textbox", name="Description").fill("hello desc")
    page.get_by_role("button", name="Upload", exact=True).click()
    page.get_by_role("link", name="Add another").click()

    # Add second
    page.locator('input[type="file"]').set_input_files("tests/tracker/multi_files_bep_v2.torrent")
    page.get_by_role("textbox", name="Path to place in registry").dblclick()
    page.get_by_role("textbox", name="Path to place in registry").fill("/multi file bep")
    page.get_by_role("textbox", name="Description").click()
    page.get_by_role("textbox", name="Description").fill("hello multi")
    page.get_by_role("button", name="Upload", exact=True).click()
    page.get_by_role("link", name="Add another").click()

    page.get_by_role("link", name="Home").click()

    # Download and assert first
    page.get_by_text("single file test").click()
    page.get_by_text("single_file_bep_v2").click()
    with page.expect_download() as download_info:
        page.get_by_role("link", name="Download").click()
    download = download_info.value
    f1_location = "temp_test_download/single_file_bep_v2.torrent"
    download.save_as(f1_location)

    assert filecmp.cmp(f1_location, "tests/playwright/expected_files/single_file_bep_v2.torrent")

    # Download and assert second
    page.get_by_role("link", name="Home").click()
    page.get_by_text("multi file bep").click()
    page.get_by_text("multi_files_bep_v2").click()
    with page.expect_download() as download1_info:
        page.get_by_role("link", name="Download").click()
    download1 = download1_info.value
    f2_location = "temp_test_download/multi_files_bep_v2.torrent"
    download.save_as(f2_location)
   
    assert filecmp.cmp(f2_location, "tests/playwright/expected_files/multi_files_bep_v2.torrent")

    # ---------------------
    context.close()
    browser.close()
