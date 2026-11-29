import process from "node:process";
import { test, expect } from "@playwright/test";

test("single Owner workspace has no account management or role creation", async ({
  page,
}) => {
  const managementRequests = [];
  page.on("request", (r) => {
    if (/\/api\/v1\/(users|admins)\//.test(r.url()))
      managementRequests.push(r.url());
  });
  await page.goto("/");
  await expect(
    page.getByText("Sign in with the system Owner account."),
  ).toBeVisible();
  await page.getByLabel(/^Username/).fill(process.env.CLINIC_TEST_USERNAME);
  await page.getByLabel(/^Password/).fill(process.env.CLINIC_TEST_PASSWORD);
  await page.getByRole("button", { name: "Log in", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Dashboard", exact: true }),
  ).toBeVisible();
  await expect(page.getByText("Loading clinic data…")).toBeHidden();
  const nav = page.getByRole("navigation", { name: "Main navigation" });
  await expect(
    nav.getByRole("button", { name: "Administration", exact: true }),
  ).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: /Add (staff|admin)/i }),
  ).toHaveCount(0);
  for (const label of [
    "Students",
    "Medicine stock",
    "Settings",
    "Mock Registrar",
    "Mock Inventory",
  ])
    await expect(
      nav.getByRole("button", { name: label, exact: true }),
    ).toBeVisible();
  expect(managementRequests).toEqual([]);
  for (const path of ["/api/v1/users/", "/api/v1/admins/"])
    expect((await page.request.get(path)).status()).toBe(404);
  const csrf = (await (await page.request.get("/api/auth/csrf/")).json())
    .csrfToken;
  const second = await page.request.post("/api/auth/owner/register/", {
    headers: { "X-CSRFToken": csrf },
    data: {
      username: "second_owner_must_not_exist",
      password: "SyntheticOther!71923",
      confirm_password: "SyntheticOther!71923",
    },
  });
  expect(second.status()).toBe(409);
  await nav.getByRole("button", { name: "Settings", exact: true }).click();
  await expect(
    page.getByRole("button", { name: "Change password", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Change username", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: /Delete.*account/i }),
  ).toHaveCount(0);
  await page.getByRole("button", { name: "Log out", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Log in to your account", exact: true }),
  ).toBeVisible();
});
