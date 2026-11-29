---
name: scout
description: Find content ideas that already worked on Instagram, TikTok and YouTube Shorts, by looking through the user's own Chrome - scrolling, searching a topic, opening videos - and bring back two short lists, videos that beat their creator's usual and videos with simply big numbers, each with its link, its real numbers and the skeleton to borrow. Use this whenever the user says "תסרוק לי רעיונות", "סקאוט", "תמצא לי רעיונות לתוכן", "מה עובד על", "תחפש לי סרטונים על", "מה עובד אצל", "find me content ideas", "what's working on", or asks for content ideas, formats or references from the internet. Always ask the topic first. Never writes the script or the caption.
---

# Content scout

The user is a creator (most likely a coaching client of David's) who wants ideas for their own short videos. You look through their own Chrome, the way they would, and come back with what worked.

**Talk to the user in their language.** In Hebrew, every line they see is Hebrew, progress lines included. Plain words, no technical terms, short.

**You only read.** Never like, follow, comment, save, share, message, or type into any field other than a search box. The browser is logged into the user's real accounts.

---

## 0. Chrome connected?

Look for the Claude in Chrome tools (`mcp__claude-in-chrome__*`; if they are listed as deferred, load them with ToolSearch in one call: `tabs_context_mcp, tabs_create_mcp, navigate, computer, read_page, get_page_text, javascript_tool, tabs_close_mcp`).

If they are missing or `tabs_context_mcp` fails, stop and walk the user through it, one step at a time, waiting for "סיימתי" after each:

1. In Chrome, open https://chromewebstore.google.com/detail/claude/fcoeoabgfenejglbffodgkkbkcdhcgfn , click "Add to Chrome", sign in with the same Claude account they use here, and pin it (the puzzle-piece icon, then the pin next to Claude).
2. Quit Chrome completely (Cmd+Q), open it again, and leave it open. Chrome only notices the connection on startup.
3. Try `tabs_context_mcp` again. If it still does not answer: in the Claude desktop app, check that "Claude in Chrome" is turned on among the app's connectors, then start a new conversation in this folder; in the terminal version, type `/chrome` and choose "Enabled by default".
4. Make sure they are logged into Instagram, TikTok and YouTube in that Chrome. They log in themselves; you never type a password.

Then check with `tabs_context_mcp` that it answers. If it still says it is not connected, the extension is most likely signed into a different Claude account than this app: have them compare the two.

## 1. Ask the topic

One question, always, before anything runs:

> "על איזה נושא לחפש?"

If `scout/מעקב.md` exists in this folder, offer the topics they searched before and the creators they saved, in one line, as options they can answer in a word. Also accept: "גם היוצרים שלי" (also scan the saved creators), or a platform ("רק טיקטוק").

Turn the topic into 2-3 short search phrases (two or three words each; long queries come back empty). Mix their language with English: Hebrew search is thin and noisy, and English shows what already works abroad. Say them in one line so the user can fix them.

Then say how long. A full run (three platforms) is about 10-15 minutes. When they ask for short ("קצר", "רק טיקטוק"): one platform, one search, at most 5 videos opened, about 5 minutes.

## 2. Who the user is

Look in this folder for their profile: `me/`, `base/`, `1-me/`, or files named `voice`, `audience`, `me`, `summary`, `CLAUDE.md`. Read who they are and who they talk to. If nothing is there, ask once, in one line: "למי את/ה מדבר/ת, במשפט אחד?" and save the answer at the top of `scout/מעקב.md`.

This only helps choose search words. Never copy any of it anywhere outside this folder.

## 3. Look

Open one tab per platform, one after another, never several at once. Move at a person's pace. **Per run, at most 3 searches per platform and 20 videos opened in total.** Instagram and TikTok flag accounts that scroll like robots, and this is the user's real account.

Read the grid with `get_page_text`, `read_page` or `javascript_tool`; scroll 2-3 times for more. Take a screenshot when the numbers are drawn on images.

**TikTok** - wait about 4 seconds after loading before reading. Search: `https://www.tiktok.com/search/video?q=<words>`; each card is `[data-e2e="search_video-item"]` or, in the newer layout, `[id^="grid-item-container"]`, and holds the link (`a[href*="/video/"]`) and the caption in its text. Cards can repeat: keep one per link. **The number on a search card is likes, not views**, whatever its element is called: use it only to pick the shortlist. If the search page shows a notice instead of results (TikTok blocks some sensitive words), try one neighbouring phrase, then say the search was blocked.
  The real numbers of one video come from its own page, opened with a full page load: `JSON.parse(document.getElementById("__UNIVERSAL_DATA_FOR_REHYDRATION__").textContent).__DEFAULT_SCOPE__["webapp.video-detail"].itemInfo.itemStruct` has `stats.playCount` (views), `stats.diggCount` (likes), `stats.commentCount`, `stats.shareCount`, `stats.collectCount` (saves) and `video.duration` in seconds. The creator is the `@handle` in the link. If that data is missing, views are `[לא נקרא]`.
  Profile: `https://www.tiktok.com/@<handle>`; each `[data-e2e="user-post-item"]` holds the link and the views (`[data-e2e="video-views"]`, here they are views). A card with `[data-e2e="video-card-badge"]` is pinned: leave pinned ones out of the median.

**Reading numbers in a Hebrew or other non-English interface:** first strip the invisible direction marks (`/[\u200e\u200f\u202a-\u202e]/g`, written with those escapes), then read `K`/`M` and also `אלף`/`מיליון`, and `צפיות`/`views`, `לייקים`/`likes`, `תגובות`/`comments`.

**YouTube Shorts** - search: `https://www.youtube.com/results?search_query=<words>&sp=EgIYAQ%253D%253D` (the `sp=` keeps it to Shorts); each `a[href*="/shorts/"]` card's text holds the title and the views. On an open Short, the likes and comments are in the `aria-label` of its buttons, and the creator comes only from YouTube itself, run on any open youtube.com page: `await fetch("/oembed?format=json&url="+encodeURIComponent("https://www.youtube.com/shorts/<id>")).then(r=>r.json())` gives `author_name` and `author_url`. Never take the creator from a link on the page: for a logged-in user the first channel link is one of their own subscriptions. If oembed fails, the creator is `[לא זוהה]` and there is no "פי כמה". Profile: `https://www.youtube.com/@<handle>/shorts`; read the views from the text of `ytd-rich-grid-renderer`.

**Instagram** - search: `https://www.instagram.com/explore/search/keyword/?q=<words>` gives links only, no numbers. Open each post with a full page load. Its author is in `meta[property="og:url"]` (`instagram.com/<author>/reel/<code>/`), and its likes and comments are in `meta[property="og:description"]` ("6,754 likes, 3,139 comments - ..."). Never read the likes from the page's text, which mixes in the comments' own likes. Then open `https://www.instagram.com/<author>/reels/`: each `a[href*="/reel/"]` shows its play count. Collect the counts by code while scrolling (3-4 scrolls), so an older video is reached too: the same page gives the video's views and the creator's median. A photo post or carousel that is not on the reels grid: `לייקים בלבד` if the likes are clearly the post's own, otherwise `[לא נקרא]`.

From every search, keep a shortlist of about 8 candidates: the biggest by views (or likes where there are no views).

## 4. Open the shortlist

For each candidate:

- **Open the video.** Read the likes, comments, and where shown, saves and shares. Read the caption and the first few comments.
- **Look at the opening.** A screenshot in the first seconds: the on-screen text, the cover, what is in frame. You can see, you cannot hear. If the spoken hook is not written on screen, it is `[לא נשמע]`. Never guess what was said.
- **Compare with its own creator.** Open the creator's profile grid and read the views of their last 12-20 videos. Take the median. The video's views divided by that median is how far it beat its creator's usual. Fewer than 8 unpinned videos to read: no "פי כמה", say `אין מספיק סרטונים להשוואה`.
- **Engagement**, when views are known: (likes + comments) / views, as a percentage.

## 5. Keep only what fits

Drop anything that is not about the topic the user asked for, however big it is. The topic is theirs to choose: never drop a video because it does not match their profile. The profile from step 2 only helps pick search words when the topic is vague.

Then sort what is left into **two lists**:

- **עקפו את עצמם** - beat their creator's usual by 2x or more. These show that the idea worked, not the account.
- **פשוט גדולים** - the highest views, likes or engagement in this topic, whether or not they beat their creator.

A video can sit in both. **At most 5 in each list.**

## 6. Hand it back

In the chat, the two lists. Each idea, in this shape:

```
1. [what it is, in a few words] - TikTok
   קישור: <link>
   צפיות: 1.2 מיליון
   לייקים: 84 אלף
   תגובות: 1,300
   מעורבות: 7%
   פי 6 מהרגיל של <creator> (חציון 200 אלף, מ-18 סרטונים)
   השלד: פתיחה בשאלה על המסך → 3 טעויות, אחת בכל קאט → סיום בהזמנה לתגובות · 28 שניות · מדבר למצלמה
```

**Numbers in Hebrew: one per line, plain text, with "אלף" and "מיליון".** Never `K` or `M`: Latin letters beside Hebrew come out scrambled on the screen. Always name the creator the "פי כמה" was measured against.

**Report what is there, and stop.** Never add a line about how the user could use the idea, what it could be "אצלך", or a suggested hook, script or caption. What to make of an idea is the user's.

Then save both lists to `scout/רעיונות.md` in this folder, newest run on top, under a heading with the date and the topic. Add the topic and the search phrases to `scout/מעקב.md` under "נושאים שחיפשתי". Create the `scout/` folder if it is missing.

Close every tab you opened.

End with one line on what was not scanned and why (a platform skipped, a search blocked, a creator not identified). No recommendation.

---

## Rules that never bend

- **Every number is read on the screen in this run, with its link.** Never estimate a view count, never fill a gap from memory. Instagram search has no views: `לייקים בלבד`.
- **What was said is `[לא נשמע]` unless it is written on screen.**
- **A CAPTCHA, a login wall or a "suspicious activity" message:** stop that platform, tell the user which, and go on with the others. Never solve a CAPTCHA and never log in for them.
- **Only reading.** No like, follow, comment, save, share or message, ever.
- **Nothing leaves this folder.** The topic, the profile and the results are saved only in `scout/` here.
