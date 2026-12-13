// Started only by the opt-in Django integration suite. Credentials arrive via stdin.
import { createServer } from "node:http";
import assert from "node:assert/strict";
import { once } from "node:events";
import next from "next";
import { chromium } from "playwright";

let stage = "startup";
let browser;
try {
  let input = "";
  for await (const chunk of process.stdin) input += chunk;
  const { admin, customer, sales, password, branch } = JSON.parse(input);
  const app = next({ dev: false, hostname: "127.0.0.1" });
  await app.prepare();
  const server = createServer(app.getRequestHandler());
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  const url = "http://127.0.0.1:" + server.address().port;
  browser = await chromium.launch({ channel: "chrome" });
  const page = await browser.newPage();
  page.setDefaultTimeout(10000);
  const observed = [];
  page.on("console", (message) => observed.push(message.text()));
  page.on("response", (response) => {
    if (["document", "fetch"].includes(response.request().resourceType())) {
      observed.push(response.text().catch(() => ""));
    }
  });
  const cookies = async () =>
    (await page.context().cookies()).filter((c) => c.name.startsWith("pw-"));
  const login = async (email, secret = password) => {
    await page.goto(url + "/login");
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password", { exact: true }).fill(secret);
    await page.getByRole("button", { name: "Sign in" }).click();
  };
  stage = "anonymous";
  await page.goto(url + "/app/dashboard");
  await page.waitForURL(url + "/login");
  stage = "invalid";
  await login(admin, crypto.randomUUID());
  await page.locator("form").getByRole("alert").waitFor();
  stage = "admin";
  await login(admin);
  await page.waitForURL(url + "/app/dashboard");
  await page.getByRole("button", { name: "Finance" }).waitFor();
  stage = "scoped live dashboard";
  const overview = page.getByRole("region", { name: "Executive overview" });
  await overview.waitFor();
  assert.equal(await overview.locator("strong").first().innerText(), "—");
  assert.equal(
    await page.getByRole("button", { name: "Demo Data" }).count(),
    0,
  );
  stage = "branch";
  await page.getByLabel("Branch", { exact: true }).selectOption(branch);
  const before = await cookies();
  assert.equal(before.length, 2);
  assert(before.every((c) => c.httpOnly && c.secure && c.sameSite === "Lax"));
  const storage = await page.evaluate(() =>
    JSON.stringify([localStorage, sessionStorage]),
  );
  assert(before.every((c) => !storage.includes(c.value)));
  stage = "restore";
  await page.reload();
  await page.getByText("Test 1", { exact: true }).last().waitFor();
  stage = "expiration";
  await new Promise((resolve) => setTimeout(resolve, 6500));
  await page.reload();
  await page.getByText("Test 1", { exact: true }).last().waitFor();
  const after = await cookies();
  assert.equal(after.length, 2);
  assert(after.every((c) => !before.some((b) => b.value === c.value)));
  stage = "logout";
  await page.getByRole("button", { name: /User menu/ }).click();
  await page.getByRole("menuitem", { name: "Sign out" }).click();
  await page.waitForURL(url + "/login");
  assert.equal((await cookies()).length, 0);
  stage = "sales";
  await login(sales);
  await page.waitForURL(url + "/app/dashboard");
  await page.getByRole("button", { name: "Sales and CRM" }).waitFor();
  assert.equal(await page.getByRole("button", { name: "Finance" }).count(), 0);
  await page.goto(url + "/app/accounts");
  await page.waitForURL(url + "/403");
  stage = "customer";
  await login(customer);
  await page.waitForURL(url + "/account");
  await page.goto(url + "/app/dashboard");
  await page.waitForURL(url + "/403");
  stage = "response and console redaction";
  const content = (await Promise.all(observed)).join("");
  assert(!content.includes(password));
  assert(
    [...before, ...after].every((cookie) => !content.includes(cookie.value)),
  );
  await browser.close();
  process.exit(0);
} catch {
  await browser?.close();
  console.log("Failure stage " + stage);
  process.exit(1);
}
