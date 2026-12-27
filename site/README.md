# Website

`public/` is the whole site: one page, its style, fonts and favicon.
`main.js` lets a visitor drag the tools off the rail, `swing.js` holds how a
tool moves, `about.js` runs the "Learn more" pop-ups.

Cloudflare Pages serves it at <https://bricolage-site.pages.dev>. The project
`bricolage-site` is connected to this repository: a push to `main` that touches
`site/` puts `public/` online, without a build step.

No tool can be downloaded yet. Each is marked "Coming soon", and so is "Manual
download".

## Turn the downloads on

`.github/workflows/site.yml` copies the zip of each tool's current release to
`download/<host>/<tool>.zip`, for every download link in `index.html`, and
deploys the site. A link to a tool that has no release fails the run, and the
site stays as it was. It starts only by hand (Actions > site > Run workflow).

1. Turn off automatic deployments in the Pages project (Settings > Build >
   Branch control). They would put the site online without the zips.
2. In GitHub, add the repository secrets `CLOUDFLARE_API_TOKEN` and
   `CLOUDFLARE_ACCOUNT_ID` (Settings > Secrets and variables > Actions). The
   token is a custom one with the permission Account > Cloudflare Pages > Edit;
   the one for the Kompass site works.
3. Put the download buttons and read me links back in `index.html` and enable
   "Manual download". The commit that added "Coming soon" shows what it took out.
4. Run the site workflow.

## Add a tool

1. Copy an `<article>` in `public/index.html`. Set `data-tool` and both
   download links to `<host>/<tool>`, and the read me link to its folder.
   It goes on the shelf of its software, a `<section>` with room for two
   tools. A new shelf needs a link in the `tabs`.
2. Draw it as a hand tool, one numbered part per feature. The first drawing,
   `place`, is the outline that stays behind; the second, `tool`, moves. Both
   have the same `viewBox`.
3. In `DRAWINGS` in `public/main.js`, add the point it hangs from and its
   outline.
4. In its `<dialog>`, say what it does and show it at work in a drawing. Draw
   only what the tool really does, and call a drawn picture drawn. List the
   files it needs, with their sizes.
5. The page with one shelf and each pop-up fill one screen without a scroll
   bar. Check them from 360 x 640 to a large monitor.

## Preview

```sh
cd site
npx wrangler@4.154.0 pages dev
```

The download links work only on the deployed site.
