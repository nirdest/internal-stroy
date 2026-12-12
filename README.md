# internal-stroy.ru — static site

Static HTML/CSS/JS mirror of **https://internal-stroy.ru** (WordPress), published with GitHub Pages.

- **Live (test URL):** https://nirdest.github.io/internal-stroy/
- **Repository:** https://github.com/nirdest/internal-stroy
- **Production URL after DNS cutover:** https://internal-stroy.ru/
- Source branch: `main`
- Publish directory: repository root (`/`)
- `.nojekyll` disables Jekyll processing.
- All internal links and assets are **relative**, so the same tree works at
  `https://nirdest.github.io/internal-stroy/` and at the production root
  `https://internal-stroy.ru/`.
- Canonical, Open Graph and schema.org URLs intentionally stay absolute to
  `https://internal-stroy.ru`.
- The WordPress installation is **not required at runtime**.

## Layout

- `*.htm` — posts (original WordPress permalinks)
- `page/N.html`, `page/N/index.html` — paginated home archive
- `category/…`, `tag/…`, `author/…` — taxonomy and author archives
- `YYYY/MM` — date archives (noindex, as in WordPress)
- `wp-content/`, `wp-includes/`, `assets/` — mirrored theme, plugin, upload, font and search assets
- `search/`, `search-index.json` — client-side search
- `feed/`, `comments/feed/` — static RSS
- `sitemap_index.xml`, `*-sitemap.xml`, `robots.txt` — preserved SEO files
- `404.html` — GitHub Pages custom error page

## Checks

```bash
python3 tests/check_site.py
```

GitHub Actions runs the same check on every push and pull request
(`.github/workflows/ci.yml`). GitHub's `pages-build-deployment` workflow
deploys `main` automatically.

## Documentation

- [Migration notes](docs/MIGRATION.md) — architecture, URL mapping, intentional differences.
- [DNS cutover](docs/DNS-CUTOVER.md) — exact records, verification, rollback.
- [Restore WordPress](docs/RESTORE-WORDPRESS.md) — WXR import and verified restore results.

The offline backup, screenshots, audit reports and WXR file live outside the
repository in `~/Documents/internal-stroy-backup/`.
