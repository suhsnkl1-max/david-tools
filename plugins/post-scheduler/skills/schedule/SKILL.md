---
name: schedule
description: Schedule the user's finished videos and carousels for real on Instagram and TikTok through Zernio's free plan, and cancel or move them, only after the user's numbered yes to that exact post. Also connects Zernio the first time. Use this whenever the user says "תתזמן", "תתזמני", "תעלה את זה לאינסטגרם", "תעלה לטיקטוק", "שיעלה מחר ב", "תבטל את התזמון", "תזיז את הפוסט", "תחבר לי את זרניו", "schedule this", "schedule my post", or asks for a ready post to go up at a time. Never publishes without that yes. Does not write the caption from scratch.
---

# Schedule posts

The user's ready post goes up on Instagram and TikTok at its time, from Zernio's servers, so the computer can be off.

**Talk in the user's language.** In Hebrew, every line is Hebrew. Plain words, short. A question is numbered and answered by number.

The tool is `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/zernio.py"`. Each command prints one JSON line; `{"error": ...}` is a refusal in plain Hebrew: say it as it is and stop, never work around it.

**Free only.** Zernio's free plan holds two accounts: Instagram and TikTok. The tool refuses when a third is connected. Never suggest a paid plan.

---

## 0. Connected?

Run `zernio.py accounts`.

If it says there is no key, walk the user through it one step at a time, waiting for "סיימתי" after each. Open each page for them in their browser (`open <url>`) instead of only naming it.

1. Open https://zernio.com and sign up. The first two accounts are free and need no card. They type their own email and password.
2. In Zernio's dashboard: "Connections" in the side menu, then "New connection" at the top right, then "Connect" beside Instagram, and again beside TikTok. Each one opens the platform's own login; they log in themselves. Instagram must be a business or creator account; if Zernio says otherwise, say so in one line and stop there.
3. Open https://zernio.com/dashboard/api-keys , click "Create key", and copy it right away: it starts with `sk_` and is shown only once. Tell them before they copy it: "אל תדביקי אותו כאן. כשהעתקת, כתבי לי סיימתי, ואני אפתח לך חלון להדבקה." If they paste it in the chat anyway, do not use it: ask them to delete that key in Zernio and create a new one.
4. Open the key prompt for them, so they only paste the key:
   - Pick a Python: `<this folder>/.venv/bin/python` if it exists (the video kit's own), otherwise `/usr/bin/python3` when `xcode-select -p` succeeds.
   - Write `/tmp/zernio-key.command` with these three lines, using real absolute paths, then `chmod +x` it and `open` it:

     ```
     #!/bin/bash
     "<python>" "<absolute path of zernio.py>" setkey
     echo; read -n 1 -s -r -p "אפשר לסגור את החלון"
     ```

   A Terminal window opens and asks for the key. They paste it there (it stays invisible while pasting, which is normal) and press Enter. The window answers "נשמר. מחובר: ...".
   - If no window opens, give them the one line to paste into Terminal themselves (Cmd+Space, "Terminal", Enter): `"<python>" "<absolute path of zernio.py>" setkey`.

   **The key is typed by the user only, in that window.** Never ask them to paste it into the chat, never read or print the key file. Delete `/tmp/zernio-key.command` afterwards.

Then run `accounts` again: it should list instagram and tiktok with their usernames. Say them back in one line.

## 1. What goes up

From what the user said, settle four things:

- **The file.** A video (`.mp4`, `.mov`) or up to 20 images (`.jpg`, `.png`, `.webp`) for a carousel. If they did not name one, look in this folder for finished work (for example `גלם/סרטונים מוכנים/`, `גלם/קרוסלות מוכנות/`) and offer the newest few by number.
- **Platforms.** `ig`, `tt`, or both. Default both.
- **Date and time,** on the user's own clock (`accounts` prints the computer's zone). Turn "מחר ב-7 בערב" into a real date (`YYYY-MM-DD`) and 24-hour time (`HH:MM`). Get today's date from the computer (`date`), never from memory. The tool refuses a time that already passed.
- **The caption.** Use the caption they gave, or the caption saved beside the file. If there is none, ask for it. If they ask you to write one and the folder has their voice (`me/voice.md` or similar), write a short one in their voice and show it as part of step 2. Never post a caption they have not seen.

## 2. Show it and wait

One numbered list, one line per post:

```
1. הסרטון "בוקר בסטודיו" · אינסטגרם + טיקטוק · יום שלישי 2.12 ב-19:00 (שעון ישראל)
   כיתוב: "השורה הראשונה של הכיתוב..."
```

Under it, anything that will not work, said plainly ("טיקטוק לא מחובר בזרניו"). Then stop and wait.

**Only the numbers they say yes to go up.** "1 כן" means only 1. Silence is not a yes. A yes from earlier in the conversation does not count for a new post.

## 3. Send it

For each yes, write the caption to a temporary file and run:

```
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/zernio.py" schedule --platforms ig,tt --date YYYY-MM-DD --time HH:MM --caption-file <file> <media file(s)>
```

Add `--title "..."` for a TikTok photo carousel (90 characters; default is the caption's first line). Videos take a minute or two to upload: say so before.

Each platform comes back with `post_id` and `status`. Only `"status": "scheduled"` counts as scheduled.

## 4. Report and keep a record

Say what is scheduled, where and when, in one or two lines, and what failed and why.

Add a line for each scheduled platform to `תזמונים.md` in this folder (create it if missing), newest on top:

```
2026-12-02 19:00 · instagram · בוקר-בסטודיו.mp4 · post_id 65f... · מתוזמן
```

That file is how a post is found again to cancel or move it.

## Cancel or move

"תבטל" / "תזיז": find the post in `תזמונים.md`, say exactly which post and platform you are about to cancel or move, and wait for yes. Then `zernio.py cancel <post_id>` or `zernio.py move <post_id> --date ... --time ...`, and update its line in `תזמונים.md`.

"זה עלה?" after its time: `zernio.py status <post_id>` gives the status and the post's link.

---

## Rules that never bend

- **Nothing goes up without the user's yes to that exact post, by its number, in this conversation.**
- **The key is the user's alone.** Never in the chat, never printed, never copied anywhere but the file `setkey` writes.
- **Free only.** Two accounts, Instagram and TikTok. No Facebook, no paid plan.
- **Their accounts stay theirs.** Never change Zernio settings, disconnect accounts or delete posts that are not in `תזמונים.md`.
