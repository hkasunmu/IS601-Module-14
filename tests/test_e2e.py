
import os
from uuid import uuid4

import pytest
from playwright.sync_api import sync_playwright, expect


BASE_URL = os.getenv(
    "E2E_BASE_URL",
    "http://127.0.0.1:8000",
).rstrip("/")

PASSWORD = "Module14Test@2026"


@pytest.fixture
def page():
    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True,
            args=["--no-sandbox"],
        )

        context = browser.new_context()
        page = context.new_page()

        yield page

        context.close()
        browser.close()


def create_account(page):

    username = "test_" + uuid4().hex[:12]
    email = username + "@example.com"

    response = page.request.post(
        BASE_URL + "/register",
        data={
            "username": username,
            "email": email,
            "password": PASSWORD,
        },
    )

    assert response.status == 201

    return username, email


def login(page, email):

    page.goto(BASE_URL + "/login.html")

    page.locator("#email").fill(email)
    page.locator("#password").fill(PASSWORD)

    page.locator("#loginButton").click()

    expect(page).to_have_url(
        BASE_URL + "/dashboard.html"
    )

    expect(page.locator("#welcome")).not_to_have_text(
        "Welcome"
    )


def add_calculation(page, a, b, operation):

    page.locator("#a").fill(str(a))
    page.locator("#b").fill(str(b))
    page.locator("#type").select_option(operation)
    page.locator("#saveButton").click()

    expect(page.locator("#message")).to_contain_text(
        "Calculation added successfully"
    )


def test_successful_registration(page):

    username, email = create_account(page)

    login(page, email)

    expect(page.locator("#welcome")).to_contain_text(
        username
    )


def test_successful_login(page):

    username, email = create_account(page)

    login(page, email)

    assert page.evaluate(
        "localStorage.getItem('access_token')"
    ) is not None


def test_registration_short_password(page):

    username = "test_" + uuid4().hex[:12]

    response = page.request.post(
        BASE_URL + "/register",
        data={
            "username": username,
            "email": username + "@example.com",
            "password": "123",
        },
    )

    assert response.status == 422


def test_login_wrong_password(page):

    username, email = create_account(page)

    page.goto(BASE_URL + "/login.html")

    page.locator("#email").fill(email)

    page.locator("#password").fill(
        "IncorrectPassword123!"
    )

    page.locator("#loginButton").click()

    expect(page.locator("#message")).to_contain_text(
        "Invalid email or password"
    )

    assert page.evaluate(
        "localStorage.getItem('access_token')"
    ) is None


def test_complete_bread_lifecycle(page):

    username, email = create_account(page)

    login(page, email)

    # ADD
    add_calculation(page, 20, 5, "Add")

    row = page.locator("#history tr").first

    expect(row.locator("td").nth(4)).to_have_text(
        "25"
    )

    # BROWSE
    page.locator("#refreshButton").click()

    expect(row.locator("td").nth(1)).to_have_text(
        "20"
    )

    expect(row.locator("td").nth(2)).to_have_text(
        "5"
    )

    # READ
    row.get_by_role(
        "button", name="Read", exact=True
    ).click()

    expect(page.locator("#details")).to_be_visible()

    expect(page.locator("#details")).to_contain_text(
        "Result: 25"
    )

    # EDIT
    row.get_by_role(
        "button", name="Edit", exact=True
    ).click()

    expect(page.locator("#formTitle")).to_have_text(
        "Edit Calculation"
    )

    page.locator("#a").fill("50")
    page.locator("#b").fill("10")
    page.locator("#type").select_option("Multiply")

    page.locator("#saveButton").click()

    expect(page.locator("#message")).to_contain_text(
        "Calculation updated successfully"
    )

    expect(row.locator("td").nth(4)).to_have_text(
        "500"
    )

    # Confirm database persistence
    page.reload()

    expect(
        page.locator("#history tr").first
        .locator("td").nth(4)
    ).to_have_text("500")

    # DELETE
    page.once(
        "dialog",
        lambda dialog: dialog.accept()
    )

    page.locator("#history tr").first.get_by_role(
        "button", name="Delete", exact=True
    ).click()

    expect(page.locator("#message")).to_contain_text(
        "Calculation deleted successfully"
    )

    expect(page.locator("#history")).to_contain_text(
        "No calculations found"
    )


def test_division_by_zero(page):

    username, email = create_account(page)

    login(page, email)

    page.locator("#a").fill("10")
    page.locator("#b").fill("0")
    page.locator("#type").select_option("Divide")

    page.locator("#saveButton").click()

    expect(page.locator("#message")).to_contain_text(
        "Cannot divide by zero"
    )

    expect(page.locator("#history")).to_contain_text(
        "No calculations found"
    )


def test_invalid_operation(page):

    username, email = create_account(page)

    login(page, email)

    token = page.evaluate(
        "localStorage.getItem('access_token')"
    )

    response = page.request.post(
        BASE_URL + "/calculations",
        headers={
            "Authorization": "Bearer " + token
        },
        data={
            "a": 10,
            "b": 5,
            "type": "Invalid",
        },
    )

    assert response.status == 422


def test_unauthorized_access(page):

    response = page.request.get(
        BASE_URL + "/calculations"
    )

    assert response.status == 401

    page.goto(BASE_URL + "/dashboard.html")

    expect(page).to_have_url(
        BASE_URL + "/login.html"
    )


def test_user_isolation(page):

    username, email = create_account(page)

    login(page, email)

    add_calculation(page, 10, 5, "Add")

    row = page.locator("#history tr").first

    expect(row.locator("td").nth(4)).to_have_text(
        "15"
    )

    calculation_id = row.locator("td").first.inner_text()

    page.locator("#logout").click()

    expect(page).to_have_url(
        BASE_URL + "/login.html"
    )

    other_username, other_email = create_account(page)

    login(page, other_email)

    expect(page.locator("#history")).to_contain_text(
        "No calculations found"
    )

    token = page.evaluate(
        "localStorage.getItem('access_token')"
    )

    headers = {
        "Authorization": "Bearer " + token
    }

    url = BASE_URL + "/calculations/" + calculation_id

    assert page.request.get(
        url,
        headers=headers,
    ).status == 404

    assert page.request.put(
        url,
        headers=headers,
        data={
            "a": 100,
            "b": 5,
            "type": "Add",
        },
    ).status == 404

    assert page.request.delete(
        url,
        headers=headers,
    ).status == 404
