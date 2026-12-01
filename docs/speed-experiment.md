# Speed profile experiment

Status: experimental, not released as a new subscription. The stable Essentials Light PC list on main is unchanged.

## Audit (2026-12-01)

Public upstream snapshot of the 20 baseline subscriptions documented in essentials-light-pc.md plus the generated supplement. Exact trimmed text and conditional context were compared. Counts include inactive conditional entries and are not uBO engine counters.

- 427,691 per-list distinct entries; 427,157 globally distinct rule/context pairs; 534 repeated pairs.
- 322,820 network/other entries; 104,337 cosmetic/scriptlet entries (heuristic classification).
- Essentials Light PC: 28,073 entries, zero exact rule/context overlaps with baseline; 26,497 network/other; 1,576 cosmetic/scriptlet; 25 generic cosmetic candidates.
- Generic cosmetic candidates overall: 41,674. Largest contributors: EasyList Cookie Notices 15,275; EasyList 13,635; EasyList Social Widgets 9,755; EasyList Newsletter Notices 1,204; EasyList Other Annoyances 790.
- These are static counts, not a measured latency improvement. Semantically equivalent but differently written filters may remain.

## Candidate profiles

A: Existing stable baseline and Essentials Light PC supplement with standard cosmetic filtering.

B: Same subscriptions, same settings, except enable uBO Dashboard > Filter lists > Ignore generic cosmetic filters. This is reversible and does not change network filter subscriptions; visual ad hiding and nuisance suppression may degrade. Keep disabled for the normal profile unless the tradeoff passes acceptance.

No additional subscription: adding a list cannot reduce the cost of already active filters. Do not remove malware, phishing, privacy or unbreak lists for a numerical reduction. The supplement depends on its documented baseline; do not casually disable entire baseline lists.

## Acceptance

Use disposable Firefox test profiles and public, non-authenticated pages. Keep browser version, VPN endpoint, content, other extensions and cache state comparable. Alternate A/B runs, at least five per profile, compare medians of navigation timings, request counts and transferred bytes separately for cold/warm cache. Record local aggregate metrics only. Check visual ads, sponsored elements, cookie/notification usability, login and media controls using non-sensitive test fixtures. No automatic prefetch of unvisited pages, no external scripts, no credential/profile/history collection, no telemetry.

Accept a speed variant only after a repeatable gain without material loss of ad blocking, privacy, security or required functionality. If B fails, revert the checkbox. No new filter file, workflow or browser change is warranted until an independently useful rule set is identified.

References:
- https://github.com/gorhill/uBlock/wiki/Dashboard%3A-Filter-lists
- https://github.com/gorhill/uBlock/wiki/Filter-Performance
- https://firefox-source-docs.mozilla.org/devtools-user/network_monitor/performance_analysis/index.html
