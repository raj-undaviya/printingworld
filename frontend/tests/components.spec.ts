import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import * as format from "../src/lib/format";
test("Indian formatting and invalid values", () => {
  expect(format.formatCurrency("12345678.90")).toBe("₹1,23,45,678.90");
  expect(format.formatCurrency("9007199254740993.12")).toBe(
    "₹9,00,71,99,25,47,40,993.12",
  );
  expect(format.formatNumber(123456)).toBe("1,23,456");
  expect(format.formatCurrency(0)).toBe("₹0.00");
  expect(format.formatWeight(1250, "kg")).toBe("1.25 kg");
  expect(format.formatSpools(1)).toBe("1 spool");
  expect(format.formatDuration(3661)).toBe("1h 1m 1s");
  expect(format.formatDate("2026-02-31")).toBe("—");
  expect(format.formatDateTime(0)).toContain("1970");
  expect(format.formatPercentage(0)).toBe("0%");
  expect(format.formatPrinterProgress(101)).toBe("—");
  for (const value of [null, undefined, NaN, Infinity, "", "invalid"])
    expect(format.formatCurrency(value)).toBe("—");
});
test.describe("Development showcase", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/dev/components");
    await expect(
      page.getByRole("heading", { name: "Component library" }),
    ).toBeVisible();
    await page.evaluate(() => document.fonts.ready.then(() => true));
  });
  test("theme selection persists and follows system", async ({ page }) => {
    await page.emulateMedia({ colorScheme: "dark" });
    const html = page.locator("html");
    await expect(html).toHaveClass("light");
    await page.getByLabel("dark theme").click();
    await expect(html).toHaveClass("dark");
    await page.reload();
    await expect(html).toHaveClass("dark");
    await page.getByLabel("system theme").click();
    await page.emulateMedia({ colorScheme: "light" });
    await expect(html).toHaveClass("light");
    await page.emulateMedia({ colorScheme: "dark" });
    await expect(html).toHaveClass("dark");
  });
  test("sort, search, filter, select, paginate, recover", async ({ page }) => {
    const rows = page.locator("tbody tr");
    await expect(rows).toHaveCount(4);
    await page.getByRole("button", { name: "Name", exact: true }).dblclick();
    await expect(rows.first()).toContainText("Harbour");
    await page.getByRole("button", { name: "Next", exact: true }).click();
    await expect(page.getByText("Page 2 of 2")).toBeVisible();
    await page.getByLabel("Search Examples").fill("Atlas");
    await page.getByLabel("Select Atlas").check();
    await expect(page.getByText("1 selected")).toBeVisible();
    await page.getByLabel("statuses").selectOption("Draft");
    await expect(page.getByText("No results")).toBeVisible();
    await page.getByLabel("Search Examples").clear();
    await expect(rows).toHaveCount(3);
    await page.getByLabel("Table state").selectOption("Loading");
    await expect(
      page
        .getByText("Loading", { exact: true })
        .filter({ visible: true })
        .first(),
    ).toBeVisible();
    await page.getByLabel("Table state").selectOption("Error");
    await page.getByText("Retry").click();
    await expect(rows).toHaveCount(3);
  });
  test("badges, disabled controls, validation, keyboard and focus", async ({
    page,
  }) => {
    await expect(page.getByText("Blocked")).toHaveAttribute(
      "data-tone",
      "error",
    );
    await expect(page.getByRole("button", { name: /Saving/ })).toBeDisabled();
    await page.getByText("Validate name").click();
    await expect(page.getByLabel("Display name")).toHaveAccessibleDescription(
      "Enter a display name",
    );
    await page.getByLabel("Display name").fill("Test");
    await expect(page.getByLabel("Display name")).toHaveAttribute(
      "aria-invalid",
      "false",
    );
    for (const name of ["Open dialog", "Open drawer"]) {
      const trigger = page.getByRole("button", { name });
      await trigger.focus();
      await page.keyboard.press("Enter");
      await expect(page.getByRole("dialog")).toBeVisible();
      await page.keyboard.press("Escape");
      await expect(trigger).toBeFocused();
      await expect(trigger).toHaveCSS("outline-style", "solid");
    }
  });
  for (const width of [1440, 1280, 768, 390])
    test("responsive and accessible " + width, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      for (const theme of ["light", "dark"]) {
        await page.getByLabel(theme + " theme").click();
        await expect(page.locator("html")).toHaveClass(theme);
        expect(
          await page.evaluate(() => document.documentElement.scrollWidth),
        ).toBe(width);
        if (width === 390) {
          expect(
            await page
              .getByRole("region", { name: "Examples" })
              .evaluate((el) => el.scrollWidth > el.clientWidth),
          ).toBe(true);
          expect(
            (await page.getByText("Open dialog").boundingBox())?.height,
          ).toBeGreaterThanOrEqual(44);
        }
        const result = await new AxeBuilder({ page })
          .include("main")
          .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
          .analyze();
        expect
          .soft(
            result.violations.map((v) => [v.id, v.nodes.map((n) => n.target)]),
          )
          .toEqual([]);
      }
    });
});
