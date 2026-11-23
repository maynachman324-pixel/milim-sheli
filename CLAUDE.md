# מילים שלי

Personal English-learning app (Hebrew UI). Two builds from one source:

- `src/milim-sheli.html` — the source. It is also published as a claude.ai Artifact (https://claude.ai/artifact/Ck78Z76KF98XGfJpF5GcBH) with capabilities db, user, sample, tts, downloads.
- `index.html` — the standalone build served by GitHub Pages. Never edit it by hand. Regenerate it with:

      python3 src/build_standalone.py src/milim-sheli.html index.html

  The build adds a full HTML skeleton, a `window.claude` shim (Claude via the user's own API key stored in localStorage; otherwise a free MyMemory translation fallback), and overrides for `translate`, `translateSentence` and `errMsg`.

When changing the app: edit `src/milim-sheli.html`, rebuild `index.html`, commit and push to `main` (Pages deploys automatically), and republish the Artifact from the same source.
