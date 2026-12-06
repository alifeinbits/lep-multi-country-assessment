# LEP API v1

Use JSON and a token provisioned by a trusted operator with `python manage.py drf_create_token USERNAME`. Send it in the `Authorization: Token …` header over HTTPS outside local development. Use `drf_create_token --reset USERNAME` to rotate a token. The current role and country assignments are evaluated on each request. Obtain country IDs from the country list.

## Routes and permissions

- **`GET /api/v1/countries/`** returns a JSON array of accessible country objects. Each has `id`, `name`, `code`, and `requires_registration_review`. LEP administrators see all countries. Other authenticated users see their assignments.
- **`GET /api/v1/countries/{id}/`** returns one country object within the caller's scope.
- **`GET /api/v1/dashboard/`** returns headquarters totals and a `countries` breakdown. It requires the LEP Administrators group.
- **`GET /api/v1/countries/{id}/dashboard/`** returns `id`, `code`, `name`, `beneficiaries`, `registered`, and `pending_review` for one accessible country.
- **`GET /api/v1/records/`** returns a paginated set of records from accessible countries. Supported query parameters are `country` (numeric ID), `status` (`registered` or `pending_review`), `program` (exact match), and the inclusive ISO dates `registered_from` and `registered_to`. Results sort by newest registration date, then newest ID.
- **`POST /api/v1/records/`** requires an administrator membership for the submitted country. Submit `country`, `beneficiary_reference`, `district`, `program`, and `registration_date`. The server chooses the status from country configuration and ignores a submitted status. A successful request returns `201` and the created record.
- **`GET /api/v1/users/`** returns a paginated directory of country assignments. LEP administrators see all assignments and country administrators see assignments in the countries they administer. Each row exposes `user_id`, `username`, `country`, and `role`. A user assigned to more than one visible country appears once per assignment.

Record and directory pages use `count`, `next`, `previous`, and `results`. Use `?page=2` to change pages and `?page_size=50` to change page size. The default is 25 and the maximum is 100.

## Examples

Fetch the Essos dashboard. The example ID assumes the database was seeded from empty.

```sh
curl -H "Authorization: Token $HQ_TOKEN" \
  http://127.0.0.1:8000/api/v1/countries/2/dashboard/
```

```json
{
  "id": 2,
  "code": "essos",
  "name": "Essos",
  "beneficiaries": 85,
  "registered": 0,
  "pending_review": 85
}
```

Create a record using an Essos administrator's token.

```sh
curl -H "Authorization: Token $ESSOS_TOKEN" -H 'Content-Type: application/json' \
  -d '{"country":2,"beneficiary_reference":"NEW-001","district":"North",
       "program":"Enterprise","registration_date":"2026-12-06"}' \
  http://127.0.0.1:8000/api/v1/records/
```

```json
{
  "id": 301,
  "country": 2,
  "beneficiary_reference": "NEW-001",
  "district": "North",
  "program": "Enterprise",
  "status": "pending_review",
  "registration_date": "2026-12-06"
}
```

## Errors and rate limits

- **400** returns field errors for invalid input. A duplicate within one country returns a `beneficiary_reference` error.
- **401** indicates missing or invalid token authentication and includes `WWW-Authenticate: Token`.
- **403** indicates a denied action. A record create uses the same response for inaccessible and nonexistent countries.
- **404** indicates a missing or inaccessible country resource or an invalid page number. A valid record filter for a country outside the caller's scope returns an empty list.
- **429** indicates a rate limit and includes `Retry-After` in seconds.

The default limits are 120 reads and 20 writes per minute per authenticated user, counted across routes. Use `API_READ_RATE` and `API_WRITE_RATE` to adjust them. Configure a shared cache with `REDIS_URL` across workers. The built-in counters are approximate under concurrency. Rate-limit public API traffic and login attempts at the proxy, where unauthenticated requests can also be controlled.
