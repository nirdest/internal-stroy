# Restoring the WordPress site

The migration did **not** receive wp-admin, SSH or database credentials.
Therefore a byte-level server backup (`wp-config.php`, database dump, plugin
and theme source) could not be produced. What was captured is a complete
**public-content** backup, which is enough to rebuild the site.

## What is in the backup

Location: `~/Documents/internal-stroy-backup/` (outside the public repository)

| Path | Contents |
|---|---|
| `export/posts.json`, `pages.json`, `categories.json`, `tags.json`, `media.json`, `users.json` | WordPress REST API export (rendered content, metadata, IDs) |
| `export/internal-stroy.wordpress.xml` | WXR 1.2 import file: 36 posts, 1 page, 99 attachments, categories, tags, authors |
| `media/` | All 99 original media files |
| `mirror/raw/` | Raw rendered HTML of every public page |
| `sitemaps/` | Original Yoast sitemaps and robots.txt |
| `screenshots/` | Before/after desktop, tablet and mobile screenshots |
| `reports/` | Audit, visual diff, Lighthouse and build reports |
| `internal-stroy-repo.bundle` | Git bundle of the static site repository |
| `internal-stroy-backup-*.tar.gz` | Compressed copy of this directory |

No passwords, API keys or private keys are present. Author e-mail addresses
were not exposed by the public API and were not captured.

## A. Rebuild the public site in WordPress (content-level restore)

1. Install WordPress 7.x on PHP 8.0+ and a web server (the original used
   nginx 1.18 + PHP 8.0.30).
2. Install the **Bam** theme, version 1.3.5 (themezhut.com/themes/bam/).
3. Install the plugins that produced the public markup:
   - Yoast SEO 21.0
   - Site Kit by Google 1.193.0
   - wp-yandex-metrika 1.1.9
4. Import `export/internal-stroy.wordpress.xml`:
   **Tools → Import → WordPress → Install Now → Upload file**.
   - The WXR file has no e-mail addresses for authors; assign the imported
     content to your new administrator after import.
   - To import the 99 media files without downloading them from the old site,
     use the flat local media directory with WP-CLI:
     ```bash
     wp plugin install wordpress-importer --activate
     wp import internal-stroy.wordpress.xml --authors=create \
       --skip=image_resize --rewrite_urls --source-dir=restore-media-flat
     ```
     `restore-media-flat/` contains one file per attachment, named by basename.
     In the verified test this produced **0 network downloads** and 99 uploaded
     files.
   - Two original `.png` URLs (`shumoizolyaciya-kvartiry-v-novostroyke-2026.png`
     and `santehnika-kollektornaya-shema-2026.png`) actually served WebP bytes
     from the old server. `restore-media-flat/` contains real PNG conversions so
     the importer stores them with the `.png` extension the content expects.
     The static site keeps the original bytes for exact size parity; browsers
     decode them by content, not by extension.
5. Set permalinks to match the original URLs:
   - **Settings → Permalinks → Custom structure:** `/%postname%.htm`
   - Category base: `category`
   - Tag base: `tag`
   - Author base: `author`
6. **Settings → Reading:** homepage shows the latest posts, 10 posts per page.
7. Recreate the menu visible in the original header:
   - Page **«Добро пожаловать на наш сайт!»** (`/welcome-page`) in the primary menu.
8. Recreate the sidebar/footer widgets: Search, Latest Posts, Latest Comments,
   Archives, Categories (the rendered markup is visible in `mirror/raw/`).
9. Configure analytics:
   - Google tag `GT-PZQS6NL` (Site Kit)
   - Yandex Metrika counter `94756510`
10. Regenerate sitemaps in Yoast and compare them with `sitemaps/`.
11. Verify 36 posts, 1 page, 12 categories, 26 tags, 99 media items, 0 comments.

## B. Full server restore (only if a Timeweb backup exists)

This is the only way to restore the exact database, users, passwords, plugin
settings, menus and widgets.

1. In the Timeweb control panel, restore the hosting backup/snapshot for
   `internal-stroy.ru` (files + MySQL database).
2. Check `wp-config.php` for the database name/user/password and table prefix.
3. Restore the database dump with `wp db import` or phpMyAdmin.
4. Restore `wp-content/` (themes, plugins, uploads) from the same backup.
5. Point DNS back to Timeweb (see the rollback section in `DNS-CUTOVER.md`).
6. Log in at `/wp-login.php` and verify settings, menus and widgets.

Without a hosting-side backup, section A is the practical restore path; server
settings, users and plugin licences must be recreated manually.

## C. Restore the static site

```bash
git clone https://github.com/nirdest/internal-stroy.git
# or, offline:
git clone ~/Documents/internal-stroy-backup/internal-stroy-repo.bundle internal-stroy
cd internal-stroy
python3 tests/check_site.py
```

The repository is self-contained: no build step, no npm, no WordPress. Push to
`main` and GitHub Pages redeploys automatically.

## Verified restore (2026-12-13)

A disposable WordPress 6.7 / PHP 8.2 container was installed, the WXR imported
with `--source-dir=restore-media-flat`, and the result checked with WP-CLI:

| Item | Result |
|---|---|
| Posts | 36 |
| Pages | 1 |
| Attachments | 99 |
| Uploaded files | 99 |
| Tags | 26 |
| Categories | 12 imported + WordPress default `Uncategorized` (0 posts) |
| Users | 2 imported authors + administrator |
| Network downloads during import | 0 |
| Permalink structure | `/%postname%.htm` |
| `GET /anglish.htm` | 200 |
| `GET /welcome-page` | 200 |
| Cyrillic-slug post | 200 |

Full log: `reports/restore_verification.txt`.

## Verification checklist after restore

- [ ] 36 posts and 1 page exist and are published.
- [ ] `/anglish.htm` and the two Cyrillic-slug posts resolve.
- [ ] `/category/...`, `/tag/...`, `/author/artur`, `/page/2`, `/2026/03` resolve.
- [ ] `/sitemap_index.xml` lists the same URLs as `sitemaps/`.
- [ ] Media files resolve from `/wp-content/uploads/...`.
- [ ] Search, RSS feed and 404 page work.
- [ ] No request is made to `internal-stroy.ru` when browsing the static copy.
