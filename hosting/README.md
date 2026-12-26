# Put the private site online with Cloudflare Pages

You need a free Cloudflare account and `bible-study-cloudflare.zip`. No terminal is needed.

1. Sign in at https://dash.cloudflare.com and open **Workers & Pages**.
2. Create an application, choose **Pages**, then the option to **upload** files (drag and drop).
3. Give it a name that does not describe the project, for example `reading-draft-27`. The name becomes the address.
4. Drop in the zip. Do not unzip it. Deploy.
5. Open the address in a private browser window. **It must ask for a password.** If it does not, delete the project at once.
6. Any user name works. The password is the one you were given with the zip.

## Update the site
Run `python tools/deploy.py`, open the project in Cloudflare, create a new deployment and drop in the new zip.
Use `SITE_PASSWORD="..." python tools/deploy.py` to keep the same password.

## Close it again
Delete the Pages project in its settings.

## If drag and drop does not work
    python tools/deploy.py
    cd site && npx wrangler login
    npx wrangler pages deploy ../out/site

## Show it without the internet
    python tools/deploy.py
    python -m http.server 8000 --bind 127.0.0.1 --directory out/site
Then open http://localhost:8000. There is no password here, but only your own computer can reach it.

## Why not Netlify
Netlify's drag and drop does not run the password check, so the Catechism quotations would be public.
