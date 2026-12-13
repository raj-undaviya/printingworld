import { expect, test, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";

test("approved SVG geometry and exports", async ({ request }) => {
  const asset = (name: string) =>
    readFileSync("public/brand/" + name + ".svg", "utf8").trim();
  const master = asset("printingworld-master");
  const mono = master.match(/<g id="monogram">(.*?)<\/g>/)![1];
  for (const theme of ["light", "dark"]) {
    const ink = theme === "light" ? "#0F172A" : "#FFFFFF";
    const expected = master.replaceAll("#FFFFFF", ink);
    for (const prefix of ["logo", "logo-full"]) {
      const name = prefix + "-" + theme;
      expect(asset(name)).toBe(
        prefix === "logo"
          ? expected.replace(/<g id="tagline".*<\/g>/, "")
          : expected,
      );
      const png = readFileSync("public/brand/" + name + ".png");
      expect([png.readUInt32BE(16), png.readUInt32BE(20)]).toEqual([2400, 531]);
    }
    expect(asset("monogram-" + theme)).toContain(
      'viewBox="30 35 435 320">' + mono.replaceAll("#FFFFFF", ink) + "</svg>",
    );
  }
  expect(await (await request.get("/icon.svg")).text()).toContain(
    mono.replaceAll("#FFFFFF", "#0F172A"),
  );
});

test("metadata, browser icons and fixed backgrounds", async ({ page }) => {
  await page.goto("/dev/components");
  await expect(page.locator('meta[name="application-name"]')).toHaveAttribute(
    "content",
    "PrintingWorld",
  );
  await expect(page.locator('meta[name="description"]')).toHaveAttribute(
    "content",
    "PrintingWorld — Engineering Beyond Dimensions",
  );
  for (const file of ["favicon.ico", "icon.svg", "apple-icon.png"]) {
    const link = page
      .locator('link[rel*="icon"][href*="' + file + '"]')
      .first();
    await expect(link).toHaveAttribute("href", new RegExp(file));
    const size = await link.evaluate(async (el) => {
      const im = new Image();
      im.src = (el as HTMLLinkElement).href;
      await im.decode();
      return [im.naturalWidth, im.naturalHeight];
    });
    expect(size[0]).toBeGreaterThan(0);
    expect(size[1]).toBe(size[0]);
  }
  for (const theme of ["light", "dark"]) {
    await page.getByLabel(theme + " theme").click();
    await expect(page.locator("html")).toHaveClass(theme);
    const logos = page.locator('img[src^="/brand/"]:visible');
    await expect(logos).toHaveCount(3);
    for (const [i, surface] of [theme, "light", "dark"].entries())
      await expect(logos.nth(i)).toHaveAttribute(
        "src",
        "/brand/logo-" + surface + ".svg",
      );
  }
});

async function checkLogo(
  page: Page,
  name: string,
  theme: string,
  capture: string,
) {
  const img = page.locator('img[src^="/brand/"]:visible');
  await expect(img).toHaveAttribute(
    "src",
    "/brand/" + name + "-" + theme + ".svg",
  );
  await expect(page.getByRole("img", { name: /PrintingWorld/ })).toHaveCount(1);
  const box = await img.evaluate(async (el) => {
    await (el as HTMLImageElement).decode();
    const { width, height, left, right, top, bottom } =
      el.getBoundingClientRect();
    let clipped =
      left < 0 || right > innerWidth || top < 0 || bottom > innerHeight;
    for (let parent = el.parentElement; parent; parent = parent.parentElement) {
      if (getComputedStyle(parent).overflow === "visible") continue;
      const r = parent.getBoundingClientRect();
      if (
        left < r.left - 1 ||
        right > r.right + 1 ||
        top < r.top - 1 ||
        bottom > r.bottom + 1
      )
        clipped = true;
    }
    return {
      width,
      height,
      clipped,
      overflow: document.documentElement.scrollWidth > innerWidth,
    };
  });
  expect(box.clipped || box.overflow).toBe(false);
  expect(
    Math.abs(
      box.height - (box.width * 320) / (name === "monogram" ? 435 : 1446.972),
    ),
  ).toBeLessThan(0.1);
  if (process.env.PW_BRAND_CAPTURE) {
    await page.mouse.move(0, 0);
    await page.evaluate(() => document.fonts.ready.then(() => true));
    await page.screenshot({
      path:
        "../docs/reports/milestone-2.4.2/screenshots/" +
        page.viewportSize()!.width +
        "-" +
        capture +
        "-" +
        theme +
        ".png",
      fullPage: true,
      animations: "disabled",
    });
  }
}

for (const [width, height] of [
  [1440, 960],
  [1280, 900],
  [768, 1024],
  [390, 844],
]) {
  test("brand across entries and navigation " + width, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await page.emulateMedia({ colorScheme: "dark" });
    await page.goto("/login");
    await page.getByLabel("system theme").click();
    await page.reload();
    await expect(page.locator("html")).toHaveClass("dark");
    const entry = width < 640 ? "logo" : "logo-full";
    await checkLogo(page, entry, "dark", "system-login");
    await page.emulateMedia({ colorScheme: "light" });
    await expect(page.locator("html")).toHaveClass("light");
    await checkLogo(page, entry, "light", "system-login");
    for (const theme of ["light", "dark"]) {
      await page.getByLabel(theme + " theme").click();
      await expect(page.locator("html")).toHaveClass(theme);
      for (const route of [
        "",
        "forgot-password",
        "reset-password",
        "403",
        "login",
      ]) {
        await page.goto("/" + route);
        await checkLogo(page, entry, theme, route || "storefront");
      }
    }
    for (const role of ["customer", "admin"]) {
      await page.goto("/login");
      await page.getByLabel("Email").fill(role + "@example.invalid");
      await page
        .getByLabel("Password", { exact: true })
        .fill(crypto.randomUUID());
      await page.getByRole("button", { name: "Sign in" }).click();
      if (role === "customer") {
        await expect(page).toHaveURL(/account$/);
        for (const theme of ["dark", "light"]) {
          await page.getByLabel(theme + " theme").click();
          await checkLogo(page, entry, theme, "account");
        }
        await page.getByText("Sign out").click();
        await expect(page).toHaveURL(/login$/);
      }
    }
    await expect(page).toHaveURL(/dashboard$/);
    await expect(page).toHaveTitle("PrintingWorld ERP");
    if (width === 768) await page.getByLabel("Expand sidebar").click();
    for (const theme of ["light", "dark"]) {
      await page.getByLabel(theme + " theme").click();
      await expect(page.locator("html")).toHaveClass(theme);
      if (width === 390) {
        await page.getByLabel("Open navigation").click();
        await expect(
          page.getByRole("dialog", { name: "PrintingWorld" }),
        ).toBeVisible();
        await checkLogo(page, "logo", theme, "drawer");
        await page.keyboard.press("Escape");
        await expect(page.getByLabel("Open navigation")).toBeFocused();
      } else {
        await expect(page.locator("aside")).toHaveCSS("width", "240px");
        await checkLogo(page, "logo", theme, "expanded");
        await page.getByLabel("Collapse sidebar").click();
        await expect(page.locator("aside")).toHaveCSS("width", "64px");
        await checkLogo(page, "monogram", theme, "collapsed");
        await page.getByLabel("Expand sidebar").press("Enter");
        await expect(page.getByLabel("Collapse sidebar")).toBeVisible();
      }
    }
  });
}
