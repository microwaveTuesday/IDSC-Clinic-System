# Clinic website

JWT update: install the updated backend requirements and run migrations before starting the application. The website uses memory-held bearer tokens with CSRF-protected session renewal; [authentication details](../docs/JWT-AUTHENTICATION.md). Existing accounts are retained.

React/Vite UI connected to Django sessions and CSRF. Follow [SETUP.md](../SETUP.md) for both servers. Inside frontend run `npm ci` then `npm run dev`. Normal address: http://localhost:5173. Default API target: http://127.0.0.1:8002; set CLINIC_API_TARGET before starting Vite to change it.

Fresh databases show first-Owner registration with automatic Dashboard login. Later visits show shared login. Settings changes own credentials; Owner manages Admin/Staff, Admin manages Staff, Staff has no Administration. Owner alone operates Mock Registrar/Inventory. Clinic features include records/statuses, dispensing/rollback, reports, restocks, notifications and light/dark theme. See [README.md](../README.md).

src/api.js handles cookies, fresh CSRF tokens, errors and pagination. Vite proxies /api. Production needs a same-origin API reverse proxy; vite preview alone does not provide it. Database-mode Clinic records and accounts persist; Registrar/default Inventory and mock-mode Clinic records reset on restart. Optional durable_mock Inventory persists; CI also verifies expired-session workspace clearing.

## Forgotten-password recovery

Forgot password opens an email dialog. The email must match an active account with a usable password; unknown emails show an error. The emailed link opens the new-password form and is removed from the address bar after capture. Successful reset requires a fresh login. See [Gmail configuration and API behavior](../docs/PASSWORD-RECOVERY.md).

`tests/password-recovery.spec.js` requires `CLINIC_TEST_EMAIL_OUTBOX` pointing to an isolated file-backend mail directory, plus the disposable Owner credentials below. It creates and removes a disposable Staff account. Never point this browser test at a real Gmail outbox or production database.

## Validation

```powershell
npm run lint
npm run build
npx playwright install chromium
```

Browser tests mutate accounts/data and credentials. Use a disposable database/backend, an isolated Owner, strong passwords and seeded mock data (CLINIC_EMPTY_START=0 and CLINIC_DATA_BACKEND=mock). The password story restores the original password.

```powershell
$env:CLINIC_TEST_BASE_URL="http://localhost:5173"
$env:CLINIC_TEST_USERNAME="your_disposable_owner"
$env:CLINIC_TEST_PASSWORD="your_disposable_owner_password"
$env:CLINIC_TEST_NEW_PASSWORD="a_different_strong_test_password"
npx playwright test clinic.spec.js password-change.spec.js owner-only.spec.js external-workflows.spec.js mock-catalog.spec.js
```

Run owner-only.spec.js against a disposable single-Owner fixture. Admin/Staff account-management stories were retired with those features. modal-focus.spec.js uses intercepted API responses.

Run the registration story separately against a freshly migrated database with no Owner or completed registration latch. It creates its own Owner:

```powershell
$env:CLINIC_TEST_FIRST_RUN="1"
npx playwright test owner-registration.spec.js
Remove-Item Env:CLINIC_TEST_FIRST_RUN
```

Point CLINIC_TEST_BASE_URL at the matching isolated frontend. Additional origins/ports need corresponding Django CORS/CSRF settings; default approved origins use port 5173. npm run test:e2e runs discovered tests; it does not provision accounts or special fixtures. Registration is skipped unless explicitly enabled.

[CURRENT-VALIDATION.md](../docs/CURRENT-VALIDATION.md) separates latest checks from historical evidence. Details: [roles](../docs/ROLE-HIERARCHY.md), [external workflows](../docs/EXTERNAL-WORKFLOWS.md), [Owner setup](../docs/OWNER-REGISTRATION.md).

Additional improvement checks: accessibility.spec.js scans seven pages in light/dark mode with axe WCAG2A/AA tags and verifies mobile navigation/dialog focus. See [IMPROVEMENT-VALIDATION.md](../docs/IMPROVEMENT-VALIDATION.md). Shared controls are in ClinicUI.jsx; credential dialogs in CredentialDialogs.jsx. API writes deduplicate inflight submissions, time out after30 seconds and retain retry keys in memory for60 seconds after network failure.

Verification CI runs thirteen distinct browser stories in four fresh fixture jobs.
The new session-expiry story clears the medical workspace after a background401.
See ../docs/VERIFICATION-RESULTS.md for executed outcomes, not just configuration.
