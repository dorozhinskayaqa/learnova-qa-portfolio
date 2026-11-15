"""The redesigned catalog, enrollment dialog and checkout remain usable."""
import pytest
from playwright.sync_api import expect

from tests.pages.checkout import CheckoutPage
from tests.pages.online_pdp import OnlinePdp
from tests.pages.seminar_pdp import SeminarPdp


def assert_fits_viewport(page):
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Horizontal overflow"


def assert_unobscured(control):
    control.focus()
    assert control.evaluate("""el => {
        const r = el.getBoundingClientRect();
        const x = r.left + r.width / 2, y = r.top + r.height / 2;
        return x >= 0 && x < innerWidth && y >= 0 && y < innerHeight
            && el.contains(document.elementFromPoint(x, y));
    }"""), "Focused action is outside the viewport or covered"


@pytest.mark.cross_browser
@pytest.mark.parametrize("width", [375, 1280], ids=["mobile", "desktop"])
def test_purchase_and_app_contact_fit_the_responsive_layout(page, width):
    page.set_viewport_size({"width": width, "height": 900})
    page.goto("/demo")
    page.get_by_role("navigation", name="Main").get_by_role("link", name="In-person", exact=True).click()
    expect(page.get_by_role("heading", level=1)).to_have_text("In-person learning")
    assert_fits_viewport(page)
    card = page.get_by_test_id("product-card").filter(has=page.get_by_role("heading", name="Visual Reports Workshop", exact=True))
    card.get_by_role("link", name="Details", exact=True).click()
    pdp = SeminarPdp(page)
    pdp.tab("Single workshop").click()
    action = pdp.control("Buy now")
    action.scroll_into_view_if_needed()
    assert_unobscured(action)
    action.click()
    dialog = pdp.options_popup
    expect(dialog).to_be_visible()
    box = dialog.get_by_test_id("dialog-content").bounding_box()
    assert box is not None and box["x"] >= 0 and box["x"] + box["width"] <= width
    assert_fits_viewport(page)
    dialog.get_by_label("Plus", exact=True).check()
    dialog.get_by_role("button", name="Buy now", exact=True).click()
    expect(CheckoutPage(page).total).to_have_text("Total: €800")
    assert_fits_viewport(page)
    pay = page.get_by_role("button", name="Pay", exact=True)
    pay.scroll_into_view_if_needed()
    assert_unobscured(pay)
    pay.click()
    expect(page.get_by_test_id("order-success")).to_be_visible()

    page.goto("/demo?scenario=app")
    page.goto("/online/course-1")
    form = OnlinePdp(page).lead_form
    form.get_by_label("Name", exact=True).fill("Alex Tester")
    form.get_by_label("E-mail", exact=True).fill("alex@example.test")
    send = form.get_by_role("button", name="Send", exact=True)
    send.scroll_into_view_if_needed()
    assert_unobscured(send)
    assert_fits_viewport(page)
    send.click()
    expect(form.get_by_text("Thank you! We will contact you soon.", exact=True)).to_be_visible()
