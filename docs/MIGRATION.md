# Migration notes — WordPress → static GitHub Pages

Source: `https://internal-stroy.ru` (WordPress 7.2, theme Bam 1.3.5, PHP 8.0.30,
nginx 1.18.0, Timeweb).

Target: this repository, published at
`https://nirdest.github.io/internal-stroy/` and, after DNS cutover,
`https://internal-stroy.ru/`.

## How the export works

1. Inventory from Yoast sitemaps + WP REST API: 36 posts, 1 page, 12 categories,
   26 tags, 99 media, 2 users, 0 comments.
2. Fetch every rendered page, including paginated archives
   (`/page/N`, taxonomy/author pagination) and noindex date archives.
3. Mirror every referenced asset (theme, plugins, uploads, fonts, avatars) and
   all 99 media originals.
4. Rewrite every internal URL to a **relative** URL so the same tree works at
   `/` and at `/internal-stroy/`.
5. Keep canonical, Open Graph, schema.org and sitemap URLs absolute to
   `https://internal-stroy.ru`.
6. Remove WordPress-only endpoints (`wp-json`, `xmlrpc.php`, `wp-login.php`,
   `wp-comments-post.php`, `admin-ajax.php`), comment forms, comment-reply JS
   and the stale development host `217.18.61.36:8694`.
7. Add static replacements:
   - client-side search at `/search/` with `/search-index.json`;
   - static RSS at `/feed/index.xml` and `/comments/feed/index.xml`;
   - `/feed`, `/feed/` and `/comments/feed` redirect pages;
   - 18 top-level attachment URLs → noindex meta-refresh to the media file;
   - `/page/1` → home redirect;
   - `404.html`.

The build tooling lives outside the public repository in
`~/Documents/internal-stroy-tools/` and is copied into the offline backup.

## URL mapping

| WordPress URL | Static output |
|---|---|
| `/` | `index.html` |
| `/post-slug.htm` | `post-slug.htm` |
| `/welcome-page` | `welcome-page.html` + `welcome-page/index.html` |
| `/category/<slug>` | `category/<slug>.html` + `category/<slug>/index.html` |
| `/tag/<slug>` | `tag/<slug>.html` + `tag/<slug>/index.html` |
| `/author/<slug>` | `author/<slug>.html` + `author/<slug>/index.html` |
| `/page/2` | `page/2.html` + `page/2/index.html` |
| `/2026/03` | `2026/03.html` + `2026/03/index.html` |
| `/feed` | redirect page → `feed/index.xml` |
| `/wp-content/...` | same path |

GitHub Pages serves extensionless URLs from the matching `.html` file and
directory URLs from `index.html`, so both the canonical no-slash form and the
trailing-slash form resolve.

## Intentional differences

1. **Comments** — WordPress had 0 comments, but every post showed an open
   comment form. The static site removes the form and shows
   “Комментарии к этой записи отключены.” This is the only significant visual
   difference on post pages.
2. **Footer attribution** — “Работает на WordPress и Bam” became
   “Статическая версия · Дизайн: Bam”.
3. **Search** — server-side `?s=` replaced by `/search/?s=` with a client-side
   index. Old `/?s=term` links are redirected to `/search/` by a small script.
4. **RSS** — `/feed` and `/feed/` are HTML redirect pages because GitHub Pages
   cannot serve an extensionless URL as XML. The feed itself is
   `/feed/index.xml`, and autodiscovery links point there.
5. **Trailing slashes** — WordPress 301-redirected `/category/foo/`,
   `/page/2/`, `/welcome-page/` to the no-slash form. The static site returns
   200 for both forms (canonical points to the no-slash production URL).
   `/post.htm/` returns 404 because a file and directory cannot share a name.
6. **Attachment pages** — 18 top-level attachment URLs get a noindex redirect
   page; 81 nested attachment URLs (`/post.htm/<slug>`) cannot be represented
   on GitHub Pages because they would require a directory named like the post
   file. They were 301s to the media file, are not linked from the site and are
   not in the sitemap. Direct media URLs are preserved.
7. **Analytics** — the live WordPress page threw
   `Cannot set properties of undefined (setting 'ec')` before initialising
   Yandex Metrika. The static copy adds the missing `window.wpym` guard, so
   Metrika/GA initialise correctly. In the test network Yandex's
   `mdd.yandex.net` presents a self-signed chain; that request is external and
   not served by this site.

## Testing

Local:

```bash
python3 -m http.server 4173          # simple static preview
python3 tests/check_site.py          # links, assets, canonicals, sitemaps, secrets
```

The full migration audit (URL parity, SEO parity, Playwright screenshots,
Lighthouse) and its reports are in
`~/Documents/internal-stroy-backup/reports/`. See `MIGRATION-REPORT.md` there
for the final numbers.

## Deployment

- GitHub Pages, source `main`, directory `/`, `.nojekyll`.
- The built-in `pages-build-deployment` workflow deploys on every push.
- `.github/workflows/ci.yml` runs the integrity checker on every push/PR.
- Do not add a `CNAME` file until the DNS cutover; doing so makes the
  `nirdest.github.io/internal-stroy/` test URL redirect to production.
