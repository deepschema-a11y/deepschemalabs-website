# Deep Schema Labs website

The company website for Deep Schema Labs, live at https://deepschemalabs.com.

- **Pages:** every page is a folder with an `index.html`, so addresses have no `.html`: Home (`/`), Products (`/products/`), About (`/about/`), Contact (`/contact/`), Privacy (`/privacy/`), Terms (`/terms/`). `404.html` stays in the root.
- **Old addresses:** `products.html`, `about.html`, `contact.html`, `privacy.html` and `terms.html` in the root are small forwarding pages that send visitors and search engines to the new addresses. If the site moves to Cloudflare Pages or Netlify, delete them and add server redirects instead (for example a `_redirects` file with `/about.html /about/ 301`), because those hosts serve `about.html` at `/about` and it would clash with the `about/` folder.
- **Product pages:** one folder per product under `products/`, each with an `index.html` (for example `products/keel/index.html` is served at `/products/keel/`):
  `the-transformer`, `spotlight`, `the-coach`, `upside`, `keel`, `launch-readiness-audit`.
- **Shared files in `assets/`:** `style.css` (site styles), `product.css` (product page components), `site.js` (menu and the interactive demos), `fonts/` (self-hosted Inter), `icons/` (favicons and home screen icons), `og/` (1200×630 share images in JPEG, with WebP copies used as card art).
- **SEO:** every page has a title, meta description, canonical URL and Open Graph tags. Product pages carry `SoftwareApplication`, `BreadcrumbList` and `FAQPage` structured data. `sitemap.xml` and `robots.txt` are in the root.
- **Checks:** `python3 scripts/check_site.py` checks headings, metadata, structured data, links and the sitemap. GitHub Actions runs it on every push.
- **FAQ structured data:** after editing an FAQ, run `python3 scripts/faq_jsonld.py` so the `FAQPage` data matches the visible questions word for word.
- **SEO agent:** a weekly GitHub Actions job uses Search Console data and Claude to improve titles, descriptions, internal links and FAQs, checks the changes and merges them automatically. See `seo-agent/README.md` for how it works and how to set it up.
- **Hosting:** GitHub Pages, deployed from `main`. Static HTML/CSS, no build step. `.nojekyll` turns off Jekyll processing.
- **Domain:** the `CNAME` file sets the custom domain to `deepschemalabs.com`.
