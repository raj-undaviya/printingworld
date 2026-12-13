import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { financialYear, indianDay, period } from "../src/lib/periods";
async function login(page: Page, role = "admin") {
  await page.goto("/login");
  await page.getByLabel("Email").fill(role + "@example.invalid");
  await page.getByLabel("Password", { exact: true }).fill(crypto.randomUUID());
  await page.getByRole("button", { name: "Sign in" }).click();
}
test("FY and inclusive dates", () => {
  expect(financialYear("2027-03-31")).toBe(2026);
  expect(period("Current financial year", "2027-04-01")).toEqual({
    from: "2027-04-01",
    to: "2028-03-31",
  });
  expect(period("Last 7 days", "2027-01-03").from).toBe("2026-12-28");
});
test("anonymous, invalid and unavailable", async ({ page }) => {
  await page.goto("/app");
  await expect(page).toHaveURL(/login/);
  if (process.env.PW_CAPTURE) {
    await page.getByLabel("Email").waitFor();
    await page.screenshot({ path: "../docs/design-previews/erp-login.png" });
  }
  await login(page, "invalid");
  await expect(page.locator("form").getByRole("alert")).toContainText(
    "password",
  );
  await login(page, "offline");
  await expect(page.locator("form").getByRole("alert")).toContainText(
    "unavailable",
  );
});
test("restore, scope, switch, logout", async ({ page }) => {
  await login(page, "sales");
  await expect(page).toHaveURL(/dashboard/);
  await expect(page.getByLabel("Branch", { exact: true })).toHaveValue("north");
  await expect(
    page.getByLabel("Branch", { exact: true }).locator("option"),
  ).toHaveCount(2);
  await page.getByLabel("Branch", { exact: true }).selectOption("south");
  await page.reload();
  await expect(page.getByLabel("Branch", { exact: true })).toHaveValue("south");
  expect(
    (await page.context().cookies()).filter(
      (c) => c.name.startsWith("pw-") && c.httpOnly,
    ),
  ).toHaveLength(2);
  await expect(page.getByText("Finance", { exact: true })).toHaveCount(0);
  await page.evaluate(() => sessionStorage.setItem("pw-branch-sales", "other"));
  await page.reload();
  await expect(page.getByLabel("Branch", { exact: true })).toHaveValue("north");
  await page.goto("/app/accounts");
  await expect(page).toHaveURL(/403/);
  await page.getByText("Sign out").click();
  await expect(page).toHaveURL(/login/);
  await page.goto("/app/dashboard");
  await expect(page).toHaveURL(/login/);
});
for (const [role, destination] of [
  ["customer", "account"],
  ["renew", "dashboard"],
  ["expired", "login"],
  ["forbidden", "403"],
  ["failure", "dashboard"],
]) {
  test("session " + role, async ({ page }) => {
    await login(page, role);
    if (role === "expired")
      await page.waitForRequest(
        (req) =>
          req.url().includes("/app/dashboard") && req.method() === "POST",
      );
    await expect(page).toHaveURL(new RegExp("/" + destination + "$"));
    if (role === "customer") {
      await page.goto("/app/dashboard");
      await expect(page).toHaveURL(/403/);
    }
    if (role === "renew")
      await expect(
        page.getByRole("heading", { name: "Dashboard" }),
      ).toBeVisible();
    if (role === "failure")
      await expect(page.getByText("Retry branches")).toBeVisible();
  });
}
for (const width of [1440, 1280, 768, 390]) {
  test("shell " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 850 });
    await login(page);
    await expect(
      page.getByRole("heading", { name: "Dashboard" }),
    ).toBeVisible();
    await expect(
      page.getByText("North Studio", { exact: true }).last(),
    ).toBeVisible();
    await expect(
      page.getByRole("navigation", { name: "Breadcrumb" }),
    ).toBeVisible();
    if (width === 390) {
      const trigger = page.getByLabel("Open navigation");
      await trigger.click();
      await expect(page.getByRole("dialog")).toBeVisible();
      await page.keyboard.press("Escape");
      await expect(trigger).toBeFocused();
      await page.keyboard.press("Enter");
      await expect(page.getByRole("dialog")).toBeVisible();
      await page
        .locator(".fixed.inset-0")
        .click({ position: { x: 8, y: 400 } });
      await expect(page.getByRole("dialog")).toHaveCount(0);
    } else {
      if (width === 768) await page.getByLabel("Expand sidebar").click();
      await page.getByLabel("Collapse sidebar").click();
      await page.getByLabel("Expand sidebar").click();
      await expect(page.locator('nav a[aria-current="page"]')).toHaveText(
        "Dashboard",
      );
    }
    if (width === 768) await page.getByLabel("Collapse sidebar").click();
    await page.getByRole("button", { name: /User menu/ }).click();
    await expect(page.getByRole("menuitem", { name: "Profile" })).toBeVisible();
    await page.keyboard.press("Escape");
    const sectionIcon = (name: string) =>
      page.getByRole("button", { name, exact: true }).locator("svg").first();
    for (const theme of ["light", "dark"]) {
      await page.getByLabel(theme + " theme").click();
      await expect(page.locator("html")).toHaveClass(theme);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBe(width);
      await page.mouse.move(0, 0);
      if (process.env.PW_CAPTURE)
        await page.screenshot({
          path: "../docs/design-previews/erp-" + width + "-" + theme + ".png",
        });
      if (width === 390) await page.getByLabel("Open navigation").click();
      const accent =
        theme === "light" ? "rgb(0, 67, 168)" : "rgb(141, 180, 255)";
      await expect(sectionIcon("Overview")).toHaveCSS("fill", accent);
      await expect(sectionIcon("Product Management")).toHaveCSS("fill", "none");
      if (width === 390) await page.keyboard.press("Escape");
      const result = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
        .analyze();
      expect
        .soft(
          result.violations.map((v) => [v.id, v.nodes.map((n) => n.target)]),
        )
        .toEqual([]);
    }
    await page.setViewportSize({ width, height: 500 });
    await page.mouse.move(width - 40, 360);
    await page.mouse.wheel(0, 300);
    await expect
      .poll(() => page.evaluate(() => window.scrollY))
      .toBeGreaterThan(0);
    await page.setViewportSize({ width, height: 850 });
    if (width === 768) await page.getByLabel("Expand sidebar").click();
    if (width === 390) await page.getByLabel("Open navigation").click();
    await page.getByRole("button", { name: "Sales and CRM" }).click();
    await page
      .getByRole("navigation", { name: "ERP navigation" })
      .getByText("Customers")
      .click();
    await expect(
      page.getByRole("heading", { name: "Customers" }),
    ).toBeVisible();
    await expect(page.getByRole("dialog")).toHaveCount(0);
    if (width === 390) await page.getByLabel("Open navigation").click();
    await expect(sectionIcon("Sales and CRM")).toHaveCSS(
      "fill",
      "rgb(141, 180, 255)",
    );
    await expect(sectionIcon("Overview")).toHaveCSS("fill", "none");
    if (width === 1440) {
      await page.goto("/app/catalogue");
      await page.getByLabel("light theme").click();
      await expect(sectionIcon("Product Management")).toHaveCSS(
        "fill",
        "rgb(0, 67, 168)",
      );
      if (process.env.PW_CAPTURE)
        await page.screenshot({
          path: "../docs/design-previews/erp-catalogue.png",
        });
      if (process.env.PW_CAPTURE)
        await page.locator("aside").screenshot({
          path: "../docs/design-previews/catalogue-sidebar.png",
        });
    }
  });
}
for (const [role, allowed, hidden] of [
  ["factory_operations", "Manufacturing", "Finance"],
  ["warehouse_management", "Warehouse and Procurement", "Finance"],
  ["accounts", "Finance", "Manufacturing"],
])
  test(role + " navigation", async ({ page }) => {
    await login(page, role);
    await expect(page.getByRole("button", { name: allowed })).toBeVisible();
    await expect(page.getByRole("button", { name: hidden })).toHaveCount(0);
  });
test("single and empty branches", async ({ page }) => {
  const branch = page.getByLabel("Branch", { exact: true });
  await login(page, "single");
  await expect(branch).toHaveValue("north");
  await expect(branch).toBeDisabled();
  await login(page, "empty");
  await expect(branch).toHaveText("No branches");
  await expect(branch).toBeDisabled();
});
test("mobile sign-in, visibility and accessibility", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 800 });
  await page.goto("/login");
  await page.getByLabel("Show password").click();
  await expect(page.getByLabel("Password", { exact: true })).toHaveAttribute(
    "type",
    "text",
  );
  await page.getByLabel("Hide password").click();
  for (const theme of ["light", "dark"]) {
    await page.getByLabel(theme + " theme").click();
    await expect(page.locator("html")).toHaveClass(theme);
    const scan = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
      .analyze();
    expect(scan.violations.map((v) => v.id)).toEqual([]);
  }
});
test("compact preference, filters and profile logout", async ({ page }) => {
  await login(page);
  await page.getByLabel("Collapse sidebar").click();
  await page.reload();
  await expect(page.getByLabel("Expand sidebar")).toBeVisible();
  await page
    .getByLabel("Date range", { exact: true })
    .selectOption("Custom range");
  await page.getByLabel("From", { exact: true }).fill("2025-01-01");
  await expect(page.getByText(/^2025-01-01/)).toBeVisible();
  await page.getByLabel("Branch", { exact: true }).selectOption("south");
  await page.getByRole("button", { name: /User menu/ }).click();
  await page.getByRole("menuitem", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/login/);
  expect(
    await page.evaluate(() => sessionStorage.getItem("pw-branch-admin")),
  ).toBeNull();
  await page.goto("/app/dashboard");
  await expect(page).toHaveURL(/login/);
});

for (const width of [1440, 1280, 768, 390]) {
  for (const theme of ["light", "dark"]) {
    test(`profile keyboard and accessibility ${width} ${theme}`, async ({ page }) => {
      await page.setViewportSize({ width, height: 850 });
      await login(page);
      await expect(page).toHaveURL(/dashboard/);
      await page.getByLabel(theme + " theme").click();
      await expect(page.locator("html")).toHaveClass(theme);
      const trigger = page.getByRole("button", { name: /User menu/ });
      const menu = page.getByRole("menu");
      await trigger.focus();
      await page.keyboard.press("Enter");
      await expect(trigger).toHaveAttribute("aria-expanded", "true");
      const items = menu.getByRole("menuitem");
      await expect(items.first()).toBeFocused();
      await page.keyboard.press("ArrowDown");
      await expect(items.nth(1)).toBeFocused();
      const result = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
        .analyze();
      expect(result.violations.map((v) => v.id)).toEqual([]);
      await page.keyboard.press("Escape");
      await expect(trigger).toBeFocused();
      for (const key of ["Tab", "Shift+Tab"]) {
        await trigger.press("Enter");
        await expect(items.first()).toBeFocused();
        await page.keyboard.press(key);
        await expect(menu).toBeHidden();
        await expect(trigger).not.toBeFocused();
        expect(await page.evaluate(() => document.activeElement !== document.body)).toBe(true);
      }
    });
  }
}

test("PrintingWorld fiscal dates follow Kolkata midnight independently of the revenue target", () => {
  const fy = (date: string) => period("Current financial year", indianDay(new Date(date)));
  const expected = { from: "2026-04-01", to: "2027-03-31" };
  expect(fy("2026-12-13T00:00:00Z")).toEqual(expected);
  expect(fy("2027-03-31T18:29:59Z")).toEqual(expected);
  expect(fy("2027-03-31T18:30:00Z")).toEqual({
    from: "2027-04-01",
    to: "2028-03-31",
  });
});
