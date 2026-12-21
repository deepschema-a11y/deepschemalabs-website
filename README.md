# Deep Schema Labs website

The company website for Deep Schema Labs, live at https://deepschemalabs.com.

- **Pages:** Home (`index.html`), Products (`products.html`), About (`about.html`), Contact (`contact.html`), Privacy (`privacy.html`), Terms (`terms.html`) and `404.html`.
- **Product pages:** one folder per product under `products/`, each with an `index.html` (for example `products/keel/index.html` is served at `/products/keel/`):
  `the-transformer`, `spotlight`, `ai-process-coach`, `upside`, `keel`, `launch-readiness-audit`.
- **Shared files in `assets/`:** `style.css` (site styles), `product.css` (product page components), `site.js` (menu and the interactive demos), `fonts/` (self-hosted Inter), `icons/` (favicons and home screen icons), `og/` (1200×630 share images in JPEG, with WebP copies used as card art).
- **SEO:** every page has a title, meta description, canonical URL and Open Graph tags. Product pages carry `SoftwareApplication`, `BreadcrumbList` and `FAQPage` structured data. `sitemap.xml` and `robots.txt` are in the root.
- **Checks:** `python3 scripts/check_site.py` checks headings, metadata, structured data, links and the sitemap. GitHub Actions runs it on every push.
- **FAQ structured data:** after editing an FAQ, run `python3 scripts/faq_jsonld.py` so the `FAQPage` data matches the visible questions word for word.
- **Hosting:** GitHub Pages, deployed from `main`. Static HTML/CSS, no build step. `.nojekyll` turns off Jekyll processing.
- **Domain:** the `CNAME` file sets the custom domain to `deepschemalabs.com`.
