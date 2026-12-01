# Nihongo Dictionary

A static Japanese learning dictionary with kanji and kana forms, English glosses, Simplified Chinese glosses for non-Katakana vocabulary, topic groups, audio, study progress, and a separate kana reference. Katakana uses a bold Japanese Gothic typeface inspired by street signage.

---

## 1 Build Locally

The generator uses only the Python standard library.

```bash
python3 build_dictionary.py dict.json index.html
open index.html
```

---

## 2 Update The Dictionary

Replace or update `dict.json`, then update `kanji_mappings.json`, `kanji_readings.json`, and `chinese_translations.json` for any new words before rebuilding. The generator warns when Chinese translations are missing or supplemental mapping keys do not match the source.

---

## 3 Deploy With GitHub Pages

Pushes to `main` run `.github/workflows/pages.yml`, regenerate `index.html`, and deploy the `_site` artifact to GitHub Pages. The intended custom domain is `nihongo.guotiexin.com`.

Configure the DNS host `nihongo` as a CNAME pointing to `IronCore864.github.io`, then set `nihongo.guotiexin.com` as the repository's Pages custom domain and enable HTTPS after GitHub validates DNS.

---

## 4 Data Attribution

See `ATTRIBUTION.md` for the JMdict/EDICT attribution and data licensing details.
