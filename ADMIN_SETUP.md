# Site editor: one-time setup

The editor is at https://tarunkondraju.github.io/admin/ . It needs a login connector
because GitHub Pages cannot sign you in by itself. This is free and done once.

1. On GitHub: Settings (your profile) > Developer settings > OAuth Apps > New OAuth App.
   Homepage URL: https://tarunkondraju.github.io
   Callback URL: the address your connector shows in step 2 (ends with /callback).
2. Deploy a small connector. The simplest is a free Cloudflare Worker from the
   open-source project "sveltia-cms-auth" (follow its README; it asks for the
   Client ID and Client Secret from step 1, which you paste into Cloudflare, never into the repo).
3. In `docs/admin/config.yml` remove the `#` before `base_url` and put your worker address.
4. Open /admin/, click "Login with GitHub", allow access. Done.

Daily use: choose a section on the left, press "New" or edit, fill the form, press Publish.
Pictures: "Choose an image" > Upload, or pick one you uploaded before.
The site updates in about 1-2 minutes.
