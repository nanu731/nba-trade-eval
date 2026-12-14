# NSL integration and interaction checks

## Original local preview

Run `/opt/anaconda3/bin/python stage_site.py` in the project directory. NSL_SITE can point to another local portfolio checkout with the same Git objects. The script exports cached revision `f2fbf7e32a417b83193f42cac0e91c51375a075a` to a fresh temporary directory, installs 327 packages from the existing npm cache with scripts disabled, then adds the Trade Lab content entry, prepared project and manifest hashes there. No fetch, push, publication, or edit to the portfolio checkout occurs.

The temporary build uses local copies of the three typefaces through CSS. The original Astro font processor opens a temporary HTTP listener, which this environment disallows. The preview keeps the portfolio shell, site navigation, project list, release verifier and content security policy. Site-specific overrides use CSS scope. The standalone version uses system fallback fonts when the NSL fonts are absent. This tests the cached portfolio snapshot. The live deployment and its latest revision have not been verified.

The local build produced 15 pages. The existing release command checked nine project pages, their inline script and style hashes, 13,889 assets and both project listings. Astro emitted its existing syntax-highlighting and CSP configuration warnings and an empty blog collection warning. No policy was loosened. Built Trade Lab SHA-256 was `07561fee74c3a4ef90b02247f7c46de79402866bb08ce11412ddb7d1fed5c74c`.

## Browser and numerical checks

Use Node 24 with Playwright and an available Chromium browser. Run `node smoke.cjs` for the standalone page or `node smoke.cjs URL` for a preview. This workspace prevents a separate terminal-launched Chromium process. The managed Playwright browser ran the same exported smoke function in a fresh tab, mapping the preview origin to the isolated dist directory. No HTTP server or public deployment was used. Both versions passed at 320, 375, 768 and 1280 pixels. The tests cover the player-to-trade flow, minutes overrides, keyboard operation, all 19 historical deals, the draft slider, linked transactions, invalid rosters, labels, overflow, season changes and team-level forecast names. These checks do not establish full assistive technology conformance.

Run `node test_engine.cjs` to check the embedded data against 15,863 Python destination comparisons, 3,480 reversible opening swaps and all 19 historical packages. The final standalone page measured about 2.09 MB before compression. The browser does all scenario math locally.

## Future UI work

Keep the NSL green and cream palette, serif headings, tabular numerals, direct signed labels, 44-pixel controls and one action per selection. The site’s existing fonts and controls suffice. Prefer a comparison table with a common zero line to a new plotting dependency. Show the two team changes while a user scrolls long rosters. Keep advanced assumptions behind disclosures. Preserve estimated player production separately from the team result.

Extend dated roster provenance to opening snapshots and test whether readers can interpret changes in playing time and availability. Only offer a legal-deal filter after dated contracts and CBA rules can be checked on both sides. Test the resulting flow with keyboard, screen reader, mobile Safari and low-vision zoom. Avoid a new UI kit or design service unless it solves a demonstrated gap.

The installed UI UX Pro Max and Web Design Guidelines resources covered chart choice, keyboard focus, touch targets and layout. Playwright covered interactions. Neither Figma nor Context7 was required. Discovery references are the [UI UX Pro Max listing](https://skills.sh/nextlevelbuilder/ui-ux-pro-max-skill/ui-ux-pro-max), [Web Design Guidelines](https://skills.sh/vercel-labs/agent-skills/web-design-guidelines) and [Vercel interface guidance](https://github.com/vercel-labs/web-interface-guidelines).

## Version 2 checks and design priorities

The updated standalone file is 2,128,899 bytes, SHA-256 `a014d4c8d5dfa7c4741767ba7924561b15fdc220c6d87d9fa659805f34a4bc4d`. The new staged page hash is `704fec0d0fd8f2a768a86c6660dd27ffd4ee84af18ad2e04d3a9fd485f57e870`. Both passed the four browser widths in smoke.cjs without page errors. The staged build again verified 15 generated pages, nine project pages, 13,889 assets and both listings. The original portfolio is unchanged.

The new tests toggle the 39-row evidence ledger, restore the frozen estimate, display break-even contributions, apply both teams’ minimums, require lower endpoints, reopen the matched swap, change Holmes’s option and inspect the diagnostic panels. The standalone and staged pages share the same calculations. The numerical checks now include all 30 teams under 19 separate interventions and the combined package. See CASES.md for the independent player checks.

The interface review prioritized clear comparisons, evidence close to the decision, keyboard controls and readable phone layouts. The evidence ledger and lower-end filter now cover the first two needs. Keep the main decision and signed changes visible. A useful next test is whether a reader can distinguish a destination gain from a two-sided deal and a refit range from a probability without coaching. Check the long roster, scrolling tables and focus after selecting a return with VoiceOver, mobile Safari and zoom. Consider adding a shared zero line for paired ranges if that test shows difficulty reading signs. No new design tool, subscription or runtime dependency was necessary.

## GitHub import

The historical hashes above describe earlier private builds. The Ponytail fixes changed the app to SHA-256 `405c88a7376c516c885ff12520b80384ef70d386a945324fcdb67f6663473666`. The current entry point is [rebuild.py](../rebuild.py). For the optional portfolio preview use `python build/stage_site.py` after the portable build. The previous live site remains unchanged.

## Third private build

The diagnostics rebuild reproduced TradeLab.html with SHA-256 `b881d13d54831a89ee232e0d55df4f07e631141bea83ea5907edec7582756533`. The cached Astro preview built 15 pages and checked nine project pages, both listings, inline script and style hashes and 13,889 assets. The staged project page SHA-256 was `50a4731acdafebbccff4a2988940356fb4e644b089be1d74dbdcd446aa7b404a`. Playwright exercised standalone and staged versions at 320, 375, 768 and 1280 CSS pixels. No live site changes.

## Fourth private build

The portable rebuild matched TradeLab.html (SHA-256 `600d5664119ca1e5b7c822889ab4c2c275e6144a06bb6c6f10a8116b5a4987a6`). The staged Astro page digest was `ca6382ca34855db010c08958b6a3e1f9c7e3f4c011dd53484696d5378ec4a201`. The cached site build verified 15 pages, nine project pages and 13,889 assets. Playwright tested the standalone page and offline portfolio copy at 320, 375, 768 and 1280 pixels. The production site remains unchanged.
