# DNS cutover — internal-stroy.ru → GitHub Pages

> **Do not run this until the GitHub Pages deployment is green and the site has
> been tested at https://nirdest.github.io/internal-stroy/.**
> The old WordPress hosting must stay online until the cutover is confirmed.

## Current DNS (observed 2026-12-13)

| Record | Value |
|---|---|
| NS | `ns1.timeweb.ru`, `ns2.timeweb.ru`, `ns3.timeweb.org`, `ns4.timeweb.org` |
| `@` A | `217.18.61.36` (Timeweb, TTL ~600) |
| `www` A | `217.18.61.36` (TTL 600) |
| MX | `10 mx1.timeweb.ru`, `10 mx2.timeweb.ru` |
| TXT | SPF `v=spf1 include:_spf.timeweb.ru ~all`, Yandex/Google/Telderi verification |

E-mail and domain verification depend on **MX/TXT/NS**. Do not change them.

## 1. Lower TTL first (24 h before cutover)

In the Timeweb DNS panel set the TTL of the `@` A/AAAA and `www` records to
**300 seconds** and wait at least the old TTL (10 minutes is enough here, but
24 hours is the safe practice).

## 2. Add the domain in GitHub

Repository → **Settings → Pages → Custom domain** → enter `internal-stroy.ru`
→ **Save**.

- If GitHub asks for domain verification, add the displayed TXT record
  `_github-pages-challenge-nirdest.internal-stroy.ru` at Timeweb. Do not skip
  this: it protects the domain from takeover.
- **Do not create a `CNAME` file by hand before this step.** A `CNAME` file
  makes the `nirdest.github.io/internal-stroy/` test URL redirect to the
  production domain.
- GitHub normally commits a `CNAME` file containing `internal-stroy.ru` when
  the custom domain is saved. Keep it in the repository.

## 3. Replace the web records at Timeweb

Keep NS, MX and TXT unchanged. Replace only the web A/AAAA/CNAME records:

### Apex `internal-stroy.ru`

Remove the old A record `217.18.61.36` and add:

| Type | Value |
|---|---|
| A | `185.199.108.153` |
| A | `185.199.109.153` |
| A | `185.199.110.153` |
| A | `185.199.111.153` |
| AAAA | `2606:50c0:8000::153` |
| AAAA | `2606:50c0:8001::153` |
| AAAA | `2606:50c0:8002::153` |
| AAAA | `2606:50c0:8003::153` |

### `www.internal-stroy.ru`

Remove the old A record and add:

| Type | Value |
|---|---|
| CNAME | `nirdest.github.io.` |

If the panel refuses a CNAME for `www`, use the same four A and four AAAA
records as the apex.

Remove any other A/AAAA records for `@` or `www` that still point at
`217.18.61.36`.

## 4. Verify propagation

```bash
dig +short A internal-stroy.ru
dig +short AAAA internal-stroy.ru
dig +short CNAME www.internal-stroy.ru
curl -I https://internal-stroy.ru/
curl -I https://www.internal-stroy.ru/
```

All four GitHub A records should appear. `curl` should return `200` with
`server: GitHub.com` (after propagation; up to the TTL).

## 5. HTTPS

In **Settings → Pages**, wait until GitHub reports the DNS check as successful,
then enable **Enforce HTTPS**. Certificate issuance can take from a few minutes
up to 24 hours. Do not enable it before the DNS check passes.

## 6. Post-cutover checks

1. `https://internal-stroy.ru/` loads with a valid certificate.
2. `https://www.internal-stroy.ru/` redirects or loads the same site.
3. A sample post, category, tag, author archive and `/sitemap_index.xml` return 200.
4. `https://internal-stroy.ru/robots.txt` points to
   `https://internal-stroy.ru/sitemap_index.xml`.
5. Search Console / Yandex Webmaster: submit the sitemap, check for coverage errors.
6. Confirm e-mail still works (send/receive a test message) — MX was untouched.

## Rollback (DNS only, no WordPress changes needed)

The old server and database are untouched. To roll back:

1. At Timeweb, restore `@` A → `217.18.61.36`.
2. Restore `www` A → `217.18.61.36` (remove the CNAME).
3. Wait for TTL 300 and verify `https://internal-stroy.ru/` is served by Timeweb.
4. Optionally remove the custom domain in GitHub Pages and delete `CNAME`.

Because the cutover only changes web DNS records, rollback does not affect
e-mail, MX, TXT or domain registration.

## Keep the old hosting

Keep the Timeweb WordPress hosting active for **at least 2–4 weeks** after the
cutover, then cancel it once:

- all URLs and redirects have been checked against the live domain,
- Search Console / Yandex Webmaster show no new errors,
- the backup has been verified (see `RESTORE-WORDPRESS.md`).
