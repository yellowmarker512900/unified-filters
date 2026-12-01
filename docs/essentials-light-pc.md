# Essentials Light PC Filterlist 2.0

This list supplements the owner's Firefox desktop uBlock Origin setup. Its subscription URL is unchanged. It is not a standalone ad blocker or a replacement for the following baseline subscriptions.

## Required baseline subscriptions

- uBlock filters: Ads, Badware risks, Privacy, Quick fixes, Unbreak, Cookie Notices and Annoyances.
- EasyList and EasyPrivacy.
- AdGuard/uBO URL Tracking Protection.
- Online Malicious URL Blocklist and Phishing URL Blocklist.
- Peter Lowe's Ad and tracking server list.
- EasyList Cookie Notices, Social Widgets, Other Annoyances, Chat Widgets, Newsletter Notices and Notifications.
- EasyList Germany (DE/CH/AT).

AI Widgets is intentionally not assumed to be active. If any baseline list is disabled or cosmetic filtering is disabled, the coverage assumptions change. Adjust BASELINE in the generator rather than treating this supplement as a full replacement.

## Build and policy

- Keep the original ten upstream sources, with source attribution, licences and comments. The deprecated ClearURLs list still contributes unique rules.
- Deduplicate exact filter text only when covered by a baseline rule or another supplement rule under identical or weaker syntactic preprocessor conditions. Do not equate different rule types, exceptions or merely similar URLs.
- Preserve conditional blocks and order; expand relative includes at their source location. The former build discarded preprocessing directives. Click2Load stays enabled through the Privacy Essentials include; duplicate direct entries are removed.
- The optional anti-paywall include was not part of the old generated list and is deliberately not newly activated. This is not a CAPTCHA bypass list.
- Strip embedded Adblock headers and distinguish upstream metadata from the supplement header.
- Reject failed downloads, malformed directives, unsafe include locations, cycles and empty sources. Build the new output before atomically replacing the old file. A failed job or non-fast-forward push must leave the published file unchanged.
- Public upstream filter text is data, never executed. No browser profile, user cookies or credentials are read.
- Run the existing public-list update automation daily at 06:17 UTC instead of weekly, with manual dispatch still available. No change-only commit is made when the file is unchanged. No new dependencies are needed.

Run offline tests: python3 -B scripts/test_essentials_light_pc.py

Generate: python3 -B scripts/build_essentials_light_pc.py

Optional audit summary: python3 -B scripts/build_essentials_light_pc.py --report report.json

## Source attribution

Upstream project and licence links are in the generated list and SOURCES/CREDITS in the generator. Each upstream licence continues to apply; no blanket relicensing is asserted. Dandelion Sprout: Dandelicence (see upstream LICENSE.md); HaGeZi: GPL-3.0; iam-py-test: CC0-1.0; Fanboy/EasyList: see upstream licence notices. Yokoffing's repository is credited; explicit redistribution terms were not established in this review.

## First checked build (2026-12-01)

Old flattened file: 52,538 rule entries / approximately 1.79 MB.
Current sources with includes expanded: 57,285 rule entries.
Baseline: 20 subscriptions, 399,670 parsed rule entries (including conditional entries and repeats).
Removed 28,693 exact baseline-covered entries and 519 exact internal duplicates.
Retained 28,073 filter entries (including conditionally active entries), 1,360,443 bytes.
Coverage is a textual/conditional proof for the current upstream snapshot, not an actual Firefox filtering or performance measurement. Updates to upstream sources may intentionally change their rules. Different filters with equivalent effects may still overlap. Unique filters remain even when their general purpose overlaps the baseline.

For rollback, restore only the list, workflow and generator-related files from the prior commit; do not reset or force-push unrelated work.
