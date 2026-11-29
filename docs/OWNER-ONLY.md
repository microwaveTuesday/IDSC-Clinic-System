# Owner-only Clinic system

## Goal and chosen scope

The project operator explicitly requested a single Owner account on 29 November
2026, after considering the assignment's requirement for at least two roles.
This implementation intentionally does not meet that two-role requirement.
It must not be presented as a multi-role system in the paper or showcase.

The Owner signs in, uses every clinic feature, manages mock external workspaces,
changes their username/password and recovers a forgotten password by email.
The Owner cannot delete or deactivate their own account. First registration
creates the only Owner; later registration remains closed. Django's database
uniqueness constraint and registration latch are preserved.

Admin and Staff roles, account directories, creation/edit/access/deletion
controls, and the Administration page are removed. The old `/api/v1/users/`
and `/api/v1/admins/` routes return 404 and no longer appear in OpenAPI.
The Django `/admin/` site is also removed so it cannot create extra accounts.
The `is_staff` response field is retained solely for session-contract
compatibility; it is a Django flag, not a Clinic role.

## Authentication and clinical API

Owner login still issues a JWT. Cookie/session authentication remains supported.
Every protected endpoint requires the active Owner. Non-owner credentials,
old non-owner sessions and JWTs are rejected even if retired groups or role
claims remain. A pre-existing reset link cannot recover a retired account.

Clinical records, student eligibility rules, reports, medicine dispensing,
rollback, restocking, idempotency, stale-write protection and integration
boundaries are preserved. Only their authorized actor changes to the Owner.
The contract contains 42 paths and 61 operations. See [API.md](../API.md).

## Existing installation cleanup

Migration `authentication.0004_owner_only` is an irreversible data cleanup.
Make a private, snapshot-consistent PostgreSQL backup and verify its archive
listing before deploying. The prepared pre-change snapshot contains one Owner,
12 non-owner accounts and the existing clinical records.

The migration rejects an inconsistent Owner identity before deleting anything.
It removes only non-owner users, their login sessions/access grants and retired
Clinic role groups. It does not update the Owner's identity, password, active
state or registration latch. Clinic tables are outside its deletion scope.
Deleting accounts cannot be undone by rolling back application code; recovery
would require an explicitly authorized restoration from the private backup.

Keep backups, manifests, credentials and reset links under ignored `.runtime/`.
Never upload them into the repository or showcase evidence package.

## Validation and task tracking

- [x] Owner-only backend and UI prepared on `integration/owner-only-system`.
- [x] Obsolete account-management code and routes removed.
- [x] Regression fixtures updated to use the Owner; legacy identities retained
      only in denial/migration tests.
- [x] First local pass: 299 tests, 297 passed and two PostgreSQL-only skips.
- [x] Frontend lint and production build passed.
- [x] OpenAPI/runtime equality: 42 paths, 61 operations.
- [x] Private live backup snapshot and archive listing verified.
- [x] Normal-hasher regression: 299 tests, 297 passed / two PostgreSQL-only skips; eight focused Owner-only tests also passed with normal hashing.
- [ ] Updated full-suite/browser stories and PR CI (includes the additional fresh-token regression).
- [ ] Reviewed merge and required production approval.
- [ ] Post-deployment check: one Owner, zero non-owners, unchanged Owner hash
      fingerprint, unchanged clinical rows and rejected retired credentials.
- [ ] Updated Owner-only showcase guide/evidence.

Earlier role-management documents, tests and showcase evidence describe the
previous revision. Historical role documents carry retirement notices. The
unfinished synthetic Staff reset exercise was canceled by this scope change.
Do not use its reset link or claim completed hosted Owner reset redemption.

Real Registrar/Inventory integration through another group's API gateway still
requires their finished APIs and agreement. Mocks do not prove that requirement.
