# מילים שלי

Personal English-learning app (Hebrew UI). Two builds from one source:

- `src/milim-sheli.html` — the source. It is also published as a claude.ai Artifact (https://claude.ai/artifact/Ck78Z76KF98XGfJpF5GcBH) with capabilities db, user, sample, tts, downloads.
- `index.html` — the standalone build served by GitHub Pages. Never edit it by hand. Regenerate it with:

      python3 src/build_standalone.py src/milim-sheli.html index.html

  The build adds a full HTML skeleton, a `window.claude` shim (Claude via the user's own API key stored in localStorage; otherwise a free MyMemory translation fallback), and overrides for `translate`, `translateSentence` and `errMsg`.

Sync: `firebase-config.js` holds the public Firebase web config (null = sync off). The build loads the Firebase compat SDK, signs in with email + password, and hands `firebase.firestore()` to the app as its `db` (same path shape as the Artifact: `data/users/{uid}/{docId}`). The user's AI key (Gemini "AIza…" free tier, or Claude "sk-ant…"; the prefix picks the provider) lives in `data/users/{uid}/secret_apikey` so it follows her to every device. Expected Firestore rules: read/write on `data/users/{uid}/{doc}` only when `request.auth.uid == uid`.

When changing the app: edit `src/milim-sheli.html`, rebuild `index.html`, commit and push to `main` (Pages deploys automatically), and republish the Artifact from the same source.

# מעקב שעות התנדבות (hitnadvut/)

A second, separate app in this repo: volunteer-hours tracking for grades 10–12 (Hebrew UI). Live site: https://hitnadvut.netlify.app (Netlify, deploys `hitnadvut/site` on every push; see `netlify.toml`). The site is the one the owner works in; its data is in Firebase project `milgs-ed171` (Firestore + Google sign-in, security rules allow only the owner's account).

- `hitnadvut/hitnadvut.html` — the source. Also published as a claude.ai Artifact (https://claude.ai/artifact/YTwhEKMSfk7anHjc5VVQqs), which keeps its own separate data and is no longer the working copy.
- `hitnadvut/site/index.html` — the site page. Never edit it by hand. Rebuild with:

      python3 hitnadvut/build_site.py

  The build wraps the source in a full page with a `window.claude` shim: `db` → Firestore (same document paths), `user` → the Google account, `downloads` → browser download / iOS share sheet, `mcp` → Google Drive file download with the sign-in's drive.readonly token (ממ״צים report).
- Other files in `hitnadvut/site/` (firebase-config.js, manifest, sw.js, icons, _headers) are hand-kept; `_redirects` is generated (Google sign-in proxied through the site's own domain for Safari).
- Data moves between copies with the app's own full backup/restore (Settings → גיבוי ושחזור).

When changing this app: edit `hitnadvut/hitnadvut.html`, run the build, commit both, and push to the branch Netlify deploys.
