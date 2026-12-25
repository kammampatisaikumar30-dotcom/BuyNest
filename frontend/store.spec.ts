import { test, expect } from "@playwright/test";
test("responsive storefront and purchase", async ({ page }) => {
  page.on("pageerror", (e) => console.error(e));
  async function checkBrand() {
    await expect(page).toHaveTitle("BuyNest \u2013 E-Commerce Management System");
    await expect(page.locator("header .logo")).toHaveText("BuyNest");
    await expect(page.locator("footer .logo")).toHaveText("BuyNest");
    await expect(page.locator("footer")).toContainText("Shop Smart. Live Better.");
  }
  await page.goto("/");
  await checkBrand();
  await expect(page.getByText("Wireless Earbuds").first()).toBeVisible();
  await page.screenshot({ path: "test-results/home.png", fullPage: true });
  await page.setViewportSize({ width: 768, height: 1024 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    768,
  );
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: "test-results/phone.png" });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    390,
  );
  await page.setViewportSize({ width: 1280, height: 800 });
  const field = (name: string) => page.locator('[name="' + name + '"]');
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true }).first().click();
  const link = (name: string) =>
    page.getByRole("link", { name, exact: true }).first().click();
  const pw = process.env.BROWSER_PASSWORD!;
  await link("Register");
  await checkBrand();
  await field("email").fill("buyer@example.org");
  await field("name").fill("Buyer");
  await field("password").fill(pw);
  await field("confirm").fill(pw);
  await button("Register");
  await expect(page.getByText("Account", { exact: true })).toBeVisible();
  await field("q").fill("earbuds");
  await button("Search");
  await checkBrand();
  await page.getByText("Wireless Earbuds").first().click();
  await button("Add to wishlist");
  await checkBrand();
  await link("Wishlist");
  await expect(page.getByText("Wireless Earbuds").first()).toBeVisible();
  await checkBrand();
  await button("Add to cart");
  await expect(page.locator(".actions b")).toHaveText("1");
  await page.locator('.actions a[href="/cart"]').click();
  await button("+");
  await checkBrand();
  await expect(page.locator(".actions b")).toHaveText("2");
  await link("Proceed to checkout");
  await checkBrand();
  for (const [k, v] of Object.entries({
    name: "Test Buyer",
    street: "1 Main",
    city: "Delhi",
    state: "Delhi",
    pin: "110001",
    phone: "9876543210",
  }))
    await field(k).fill(v);
  await button("Add address");
  await expect(field("address").locator("option")).toHaveCount(2);
  await field("address").selectOption({ index: 1 });
  await button("Place order");
  await checkBrand();
  await expect(page.getByText("Order placed").first()).toBeVisible();
  await link("Account");
  await checkBrand();
  await button("Logout");
  await expect(page.locator('.actions a[href="/login"]')).toBeVisible();
  await link("Login");
  await checkBrand();
  await field("email").fill("staff@example.org");
  await field("password").fill(pw);
  await button("Login");
  await link("Account");
  await checkBrand();
  await link("Staff dashboard →");
  await checkBrand();
  page.on("dialog", (d) => d.accept());
  await button("Mark Confirmed");
  await expect(page.getByText("Mark Processing")).toBeVisible();
});
