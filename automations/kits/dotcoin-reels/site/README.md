# site/: what the day's session needs to write out/article.md (copies, read only)

Copied from automations/sites/dotcoin (branch server/dotcoin-site); refresh them from there when
the site's rules change:
- ARTICLE_BRIEF.md (seo/), PAGE_PLAN.md (seo/): the rules, the slugs and queries per idea;
- glossary.txt (content/): `slug | term | English | definition`, the `/glossary/#<slug>` anchors;
- example.md (content/articles/blockchain.md): a finished lesson, the model for the format;
- sync.py: only `python3 -I sync.py --check out/article.md` (the session's self-check).

⟨2026-12-02⟩ The hub refreshes the workshop's copies of ARTICLE_BRIEF.md, PAGE_PLAN.md, glossary.txt and
sync.py from the live site after every site deploy (sync.py `refresh_reel_kit`); these git copies are
refreshed with each kit change.
