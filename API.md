# Clinic API: Owner-only contract

Current scope: one Owner account; no Admin or Staff roles. Canonical contract:
[openapi.yaml](openapi.yaml). Runtime schema: `/api/schema/`; Swagger: `/docs`.

OpenAPI 3.1.0: **42 paths, 61 operations, 9 public, 52 protected**.

## Authentication and Owner safety

POST `/api/v1/auth/login/` or `/api/auth/login/` with Owner username/password.
Public authentication writes require CSRF. GET `/api/auth/csrf/` provides the
cookie and token; fetch a fresh token after login or registration. Login issues
a short-lived JWT, and session cookies remain compatible. Protected calls require
the active Owner. Current database identity, session and grant state determine
access; a token's role claim cannot grant access by itself.

GET `/api/auth/setup/` reports first-Owner registration availability. POST
`/api/auth/owner/register/` registers the first and only Owner, starts a session
and issues a JWT. Subsequent registration returns 409. The Owner cannot be
removed or deactivated through the API. There is no account-management API or
Django admin URL. Old `/api/v1/users/` and `/api/v1/admins/` routes return 404.

Owner username and password changes verify the current password. Forgotten
password recovery only accepts the active Owner's saved email: unknown/retired
addresses return 404, delivery failures return 503, and 200 means the mail
transport accepted the message. Confirming a valid, single-use, 30-minute reset
link validates the replacement password and revokes previous sessions/JWTs.
`is_staff` in the compatibility session response is a Django flag, not a second
Clinic role. The role enum contains only OWNER.

## Complete operation inventory

| Method | Path | Access |
| --- | --- | --- |
| GET | `/api/auth/csrf/` | Public; CSRF for writes |
| POST | `/api/auth/login/` | Public; CSRF for writes |
| POST | `/api/auth/logout/` | Owner |
| GET | `/api/auth/me/` | Owner |
| POST | `/api/auth/owner/register/` | Public; CSRF for writes |
| POST | `/api/auth/password/change/` | Owner |
| POST | `/api/auth/password/reset/` | Public; CSRF for writes |
| POST | `/api/auth/password/reset/confirm/` | Public; CSRF for writes |
| GET | `/api/auth/setup/` | Public; CSRF for writes |
| POST | `/api/auth/token/` | Owner session; CSRF |
| POST | `/api/auth/username/change/` | Owner |
| POST | `/api/v1/auth/login/` | Public; CSRF for writes |
| GET | `/api/v1/consultations/` | Owner |
| POST | `/api/v1/consultations/` | Owner |
| GET | `/api/v1/consultations/{consultation_id}/` | Owner |
| PUT | `/api/v1/consultations/{consultation_id}/` | Owner |
| PATCH | `/api/v1/consultations/{consultation_id}/` | Owner |
| DELETE | `/api/v1/consultations/{consultation_id}/` | Owner |
| GET | `/api/v1/dashboard/` | Owner |
| GET | `/api/v1/health` | Public; CSRF for writes |
| GET | `/api/v1/health-records/` | Owner |
| POST | `/api/v1/health-records/` | Owner |
| GET | `/api/v1/health-records/{health_record_id}/` | Owner |
| PUT | `/api/v1/health-records/{health_record_id}/` | Owner |
| PATCH | `/api/v1/health-records/{health_record_id}/` | Owner |
| DELETE | `/api/v1/health-records/{health_record_id}/` | Owner |
| GET | `/api/v1/health-statuses/` | Owner |
| POST | `/api/v1/health-statuses/` | Owner |
| GET | `/api/v1/health-statuses/{status_id}/` | Owner |
| PUT | `/api/v1/health-statuses/{status_id}/` | Owner |
| PATCH | `/api/v1/health-statuses/{status_id}/` | Owner |
| DELETE | `/api/v1/health-statuses/{status_id}/` | Owner |
| GET | `/api/v1/integrations/faculty/health-status/{student_id}/` | Owner |
| GET | `/api/v1/integrations/student-portal/health-status/{student_id}/` | Owner |
| GET | `/api/v1/inventory-notifications/` | Owner |
| POST | `/api/v1/inventory-notifications/` | Owner |
| GET | `/api/v1/medicine-dispensations/` | Owner |
| POST | `/api/v1/medicine-dispensations/` | Owner |
| GET | `/api/v1/medicine-dispensations/{dispensation_id}/` | Owner |
| DELETE | `/api/v1/medicine-dispensations/{dispensation_id}/` | Owner |
| POST | `/api/v1/medicine-dispensations/{dispensation_id}/rollback/` | Owner |
| GET | `/api/v1/medicines/` | Owner |
| GET | `/api/v1/medicines/{medicine_id}/` | Owner |
| GET | `/api/v1/mock/inventory/medicines/` | Owner |
| POST | `/api/v1/mock/inventory/medicines/` | Owner |
| PATCH | `/api/v1/mock/inventory/medicines/{medicine_id}/` | Owner |
| DELETE | `/api/v1/mock/inventory/medicines/{medicine_id}/` | Owner |
| POST | `/api/v1/mock/inventory/restock-requests/{request_id}/fulfill/` | Owner |
| GET | `/api/v1/mock/registrar/students/` | Owner |
| POST | `/api/v1/mock/registrar/students/` | Owner |
| PATCH | `/api/v1/mock/registrar/students/{student_id}/` | Owner |
| GET | `/api/v1/reports/clinic-visits/` | Owner |
| GET | `/api/v1/reports/health-records/` | Owner |
| GET | `/api/v1/reports/medicine-dispensations/` | Owner |
| GET | `/api/v1/reports/medicine-inventory/` | Owner |
| GET | `/api/v1/restock-requests/` | Owner |
| POST | `/api/v1/restock-requests/` | Owner |
| GET | `/api/v1/students/` | Owner |
| GET | `/api/v1/students/{student_id}/` | Owner |
| POST | `/api/v1/students/import/` | Owner |
| GET | `/health` | Public; CSRF for writes |

## Clinical, integration and error behavior

Clinic owns health records, consultations, health statuses and dispensing history.
Registrar owns student profiles/enrollment; Inventory owns catalog and stock.
Only ACTIVE students may receive new clinical records or medicine. Existing
history remains readable for graduated/dropped-out students. All clinic actions,
including deletion, require the Owner. Deleting dispensing history does not
return stock; rollback is the separate stock-return operation.

Malformed input returns 400; unauthenticated access 401; forbidden identities
403; missing records/removed routes 404; duplicate/replay/stale-write conflicts
409; enrollment/stock business rules 422; unresolved Inventory outcomes 503.
API errors use the existing Problem Details format. Unsafe session-authenticated
requests require CSRF; bearer requests use the existing JWT authentication path.
Conditional writes use the latest updated_at in X-Record-Version. Do not treat
a proxy's weak ETag as a strong If-Match validator. Inventory mutations retain
idempotency/reconciliation safeguards. Public data responses remain no-store.

The deployed Registrar/Inventory services are mocks. Real partner gateway calls
and partner-offline evidence remain unavailable until the other groups provide
their agreed APIs. See [OWNER-ONLY.md](docs/OWNER-ONLY.md) and the clinical
integration documents for scope and storage details.
