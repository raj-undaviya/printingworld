import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
async function open(page: Page, multi = false) {
  await page.goto("/login");
  await page
    .getByLabel("Email")
    .fill(multi ? "admin@example.invalid" : "admin@dashboard.invalid");
  await page.getByLabel("Password", { exact: true }).fill(crypto.randomUUID());
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("button", { name: "Demo Data" })).toBeVisible({
    timeout: 15000,
  });
}
const revenue = (page: Page) =>
  page.locator('[aria-label="Executive overview"] strong').first();
async function capture(page: Page, name: string) {
  if (!process.env.PW_DASHBOARD_CAPTURE) return;
  await page.mouse.move(0, 0);
  await page.evaluate(() => {
    window.scrollTo(0, 0);
    return document.fonts.ready.then(() => true);
  });
  await page.screenshot({
    path: "../docs/reports/milestone-2.5.2-B/screenshots/" + name + ".png",
    fullPage: true,
    animations: "disabled",
  });
}
for (const width of [1440, 1280, 768, 390]) {
  test("Dashboard " + width, async ({ page }) => {
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.name));
    page.on("console", (e) => {
      if (/hydrated|hydration failed/i.test(e.text())) errors.push("hydration");
    });
    await page.setViewportSize({ width, height: width === 390 ? 844 : 960 });
    await open(page);
    await expect(revenue(page)).toHaveText("—");
    if (width === 1440) {
      for (const t of ["dark", "light"]) {
        await page.getByLabel(t + " theme").click();
        await capture(page, "live-" + t);
      }
    }
    const demo = page.getByRole("button", { name: "Demo Data" });
    await demo.focus();
    if (width === 1440) await capture(page, "select-demo");
    await demo.press("Enter");
    await expect(page.getByText("Loading dashboard").first()).toBeVisible();
    await expect(revenue(page)).toHaveText("₹4,20,000");
    await expect(page.getByText("₹7,40,000", { exact: true })).toBeVisible();
    for (const t of ["light", "dark"]) {
      await page.getByLabel(t + " theme").click();
      await expect(page.locator("html")).toHaveClass(t);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBe(width);
      await capture(page, "demo-" + width + "-" + t);
      const audit = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
        .analyze();
      expect(
        audit.violations.map((v) => [
          v.id,
          v.nodes[0]?.target,
          v.nodes[0]?.failureSummary,
        ]),
      ).toEqual([]);
    }
    await page.emulateMedia({ colorScheme: "light" });
    await page.getByLabel("system theme").click();
    await expect(page.locator("html")).toHaveClass("light");
    if (width === 390) {
      await page.getByLabel("Open navigation").click();
      await expect(page.getByRole("dialog")).toBeVisible();
      await capture(page, "navigation");
      await page.keyboard.press("Escape");
    }
    if (width === 1440) {
      await page.getByLabel("Collapse sidebar").click();
      await expect(page.getByLabel("Expand sidebar")).toBeVisible();
      await capture(page, "collapsed");
      await page.getByLabel("Business vertical").selectOption("Filament");
      await page.getByLabel("Sales channel").selectOption("Custom orders");
      await expect(revenue(page)).toHaveText("₹0");
      await expect(page.getByText("₹7,40,000", { exact: true })).toBeVisible();
      await capture(page, "filters");
      await page.getByLabel("Compare previous period").uncheck();
      await expect(page.getByText(/^vs /)).toHaveCount(0);
      await page
        .getByLabel("Financial year", { exact: true })
        .selectOption("2025");
      await expect(
        page.getByText("2025-04-01 – 2026-03-31", { exact: true }),
      ).toBeVisible();
      await expect(page.getByText("₹7,40,000", { exact: true })).toBeVisible();
      await page.reload();
      await expect(revenue(page)).toHaveText("₹4,20,000");
      await page.getByRole("button", { name: "Live Data" }).click();
      await expect(revenue(page)).toHaveText("—");
      await expect(page.getByText("₹7,40,000", { exact: true })).toHaveCount(0);
    }
    expect(errors).toEqual([]);
  });
}
test("Branch change discards demo and reports service failure", async ({
  page,
}) => {
  await open(page, true);
  await page.getByRole("button", { name: "Demo Data" }).click();
  await expect(revenue(page)).toHaveText("₹4,20,000");
  await page.getByLabel("Branch", { exact: true }).selectOption("south");
  await expect(page.getByText("Dashboard source unavailable.")).toBeVisible();
  await expect(revenue(page)).toHaveCount(0);
});
