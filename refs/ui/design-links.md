# Design references to browse (prepared 2026-11-29 for the owner's pick on 2026-11-30)
Found by web search; the pages were not opened one by one, so some may be paywalled or thinner than described. Pages written by tool vendors are self-interested. Pick 2 to 3 per section and send the numbers with a line on why.

## A. Galleries (where to browse screens)
1. Mobbin https://mobbin.com : full app flows, mostly mobile. Search: onboarding, create new, home, filters, settings, empty state.
2. Refero https://refero.design : polished web app screens, searchable by screen type. Dashboard guide: https://refero.design/p/dashboard-ui-best-practices/
3. Nicelydone https://nicelydone.club : screens and flows of SaaS products. Descript: https://nicelydone.club/apps/descript/components
4. SaaSUI https://www.saasui.design : real SaaS screens by type. Best-of list: https://www.saasui.design/best-saas-ui-design-inspiration
5. SaaSFrame https://www.saasframe.io : patterns library. Settings patterns: https://www.saasframe.io/patterns/settings-preferences
6. Lazyweb https://app.lazyweb.com/company/capcut : about 117 CapCut screens (onboarding, paywall, profile).

## B. By our screen
### 1. Home (what do I do now) and the projects list
- https://refero.design/p/dashboard-ui-best-practices/ (home as a launcher, not a report)
- https://adminlte.io/blog/dashboard-design-examples/ (dashboard examples)
- https://dribbble.com/serika/collections/7205471-dashboard (dashboard shots)
- Descript and CapCut screens (section A, items 3 and 6)
### 2. New project in one flow (video + campaign + recipe)
- https://contra.com/p/AEvYRQBk-video-editing-app-uiux-design-this (video editing app case study)
- https://dribbble.com/shots/24499252-Video-Editing-App-Design
- CapCut and Descript flows (section A)
### 3. Explore: many filters, one calm screen (progressive disclosure, "best for you" first)
- https://uxpin.com/studio/blog/filter-ui-and-ux
- https://blog.logrocket.com/ux-design/filtering-ux-ui-design-patterns-best-practices
- https://playbook.ebay.com/design-system/patterns/filtering-patterns
- https://baymard.com/learn/ecommerce-filter-ui
- https://www.algolia.com/de/blog/ux/information-density-and-progressive-disclosure-search-ux
- https://eleken.co/blog-posts/filter-ux-and-ui-for-saas
### 4. Controls: the Auto switch and per-decision toggles, one place per setting
- https://linear.app/blog/settings-are-not-a-design-failure
- https://zed.dev/blog/settings-ui
- https://www.saasui.design/settings-page-ui-design
- https://www.saasframe.io/patterns/settings-preferences
- https://brainy.ink/paper/the-settings-page-problem (settings sprawl; replacing ten toggles with a few presets plus one Advanced link)
- https://manual.raycast.com/settings.md
### 5. Review feed: swipe to approve or reject
- https://dribbble.com/WillTarpey/collections ("Swipe interaction")
- https://dribbble.com/shots/14447315-HeartBeat-Dating-App-Hinge-Redesign-Concept (a reworked swipe gesture)
- https://medium.com/@phillfarrugia/building-a-tinder-esque-card-interface-5afa63c6d3db (how the card interface works)
### 6. Waiting and progress (our "3 of 7 clips ready", queued, running, ready, failed)
- https://dev.to/addwebsolutionpvtltd/handling-long-running-processes-in-ui-18hm (queued as its own state, honest progress)
- https://www.mux.com/docs/frameworks/react-native-async-processing.md (preparing, ready, errored)
- https://www.capcut.com/help/ai-ultra-hd-export (a queue that looks frozen: why to show queue status)
### 7. Clipping competitors (structure and features; vendor-written, read with care)
- https://www.choppity.com/blog/best-opus-clip-alternatives/
- https://reap.video/blog/best-opusclip-alternatives-2026
- https://www.submagic.co/alternatives/vizard
- https://www.capterra.com/p/10006559/Opus-Clip/alternatives/
### 8. Clipping marketplaces (Explore and campaign pages)
- https://contra.com/p/b2RBeeXQ-content-rewards-platform-redesign-for-whop (Content Rewards redesign concept)
- https://contentrewards.com/blog/mega-clipping-guide-content-rewards
- https://docs.whop.com/memberships-and-access/third-party-apps/content-rewards

## C. What to look for (checklist)
- One primary action per screen; the next step is obvious.
- Few nouns (project, recipe, brand kit, clip, plus our campaign).
- Defaults on Auto; advanced hidden behind one control; each value says where it comes from.
- Honest waiting: queued, running, ready, failed, "n of m ready", never an invented time.
- Filters: a ready answer first, two questions at most, the rest behind "More", counts next to options.
- Empty states that name the next action. Phone first.

## Added 2026-11-30: where to look, with search keywords
- Real app screens (best for flows): Mobbin (mobbin.com), Refero (refero.design), Page Flows (pageflows.com), ScreensDesign.
- Polished visual taste: Dribbble, Behance, Savee (savee.it), Godly (godly.website), Awwwards, Land-book, Siteinspire.
- Competitor and neighbour products to study: Opus Clip, Descript, CapCut, Submagic, Captions, Riverside, VEED, Kapwing, Frame.io, Linear, Notion Calendar, Arc.
- Keywords: "video editor dashboard", "AI clip generator UI", "upload progress state", "empty state", "settings toggle auto", "onboarding wizard", "form builder", "badge status chips", "template picker", "swipe cards review", "notification center", "dark mode SaaS", "bento layout".

## Correction 2026-11-30: free sources only (Mobbin, Refero, Page Flows are mostly paywalled)
- App Store / Google Play screenshots of Opus Clip, CapCut, Submagic, Captions, Descript, VEED (free, the real competitors).
- YouTube walkthroughs ("Opus Clip walkthrough", "CapCut UI tour").
- Dribbble, Behance, Pinterest, Godly, Siteinspire, Awwwards (free to browse).
- Product Hunt gallery pages; Figma Community (free dashboard and video-app files).
