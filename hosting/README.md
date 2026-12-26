# Put the private site online

`python tools/deploy.py` makes `out/bible-study-cloudflare.zip` and prints a password.
Every page and the search text are encrypted inside the zip, so the lock works on any web host.

1. Sign in at https://dash.cloudflare.com and open **Workers & Pages**.
2. Open your project and create a new deployment, or create a new project by uploading files.
3. Drop in the zip and deploy.
4. Open the address in a private browser window. **You must see "Private draft" and a password box, and nothing else.**
   If you can read any text, take the site offline at once.

To keep the same password next time: `SITE_PASSWORD="..." python tools/deploy.py`

To see it without the internet: `python -m http.server 8000 --bind 127.0.0.1 --directory out/site`, then open http://localhost:8000

Anyone who has the password can read and copy the texts, so give it only to reviewers.
