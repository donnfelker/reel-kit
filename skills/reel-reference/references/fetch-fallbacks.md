# Fetch fallbacks: getting a reference when yt-dlp is blocked

Use this when `$K reference "<url>"` fails, and the retry with `--cookies-from-browser` failed too. Instagram, TikTok, Threads, Facebook, X and LinkedIn are the usual cases: they ask for a sign-in, show a bot check, or return an empty media response.

The goal is one local video file to pass to `$K reference <file> --name <ref>`. The post text (caption, author) is a bonus for the brief, never a substitute for the video: without frames there is no style to measure.

Adapted from the `social-fetch` skill in makerskills by Corey Haines (MIT License, Copyright (c) 2026 Corey Haines). If a `social-fetch` skill is installed, you can call it for the post text and media URLs, then continue from step 4 here.

## Rules

- Free steps first. A paid step (step 5) only runs when its key is set, and only after the user says yes to the cost.
- Session cookies and API keys are passwords. Read them from the environment or the browser, never write them to `$STATE`, the video folder, `reel.json` or a log.
- Private or deleted posts: nothing here gets them. Try the Wayback Machine (step 6) for deleted posts, then stop and ask the user to save the video.
- Space calls at least 2 s apart. A 429 (rate limit) is a failed step, not something to retry in a loop.
- Each step either produces a video file or says why it failed. After the last step, tell the user which steps ran and why each failed.

## The ladder

| Step | What | Works for | Cost |
|---|---|---|---|
| 1 | yt-dlp with browser cookies | all, when the user is logged in | free |
| 2 | Open Graph `og:video` | TikTok, some Instagram, Facebook | free |
| 3 | No-key mirror API | X | free |
| 4 | The user's logged-in browser | Instagram, Threads, LinkedIn, Facebook | free |
| 5 | ScrapeCreators or Apify | Instagram, TikTok, X, LinkedIn, Threads | paid |
| 6 | Wayback Machine | deleted or old posts | free |
| 7 | The user saves it | everything | free |

### 1. yt-dlp with cookies

Already in the skill. Check two things before moving on: the browser named is the one the user is logged in with (`chrome`, `safari`, `firefox`, `brave`, `edge`), and yt-dlp is current (`yt-dlp -U` or the package manager). An old yt-dlp is the most common cause of Instagram and TikTok failures.

```sh
$K reference "<url>" --name <ref> --cookies-from-browser chrome
```

### 2. Open Graph video

```sh
curl -sL -A "Mozilla/5.0" "<url>" | grep -oE '<meta[^>]+og:(video|video:secure_url|title|description)[^>]*>'
```

Passing: an `og:video` or `og:video:secure_url` with an `https` URL to an `.mp4`. Download it into its own folder and measure the file:

```sh
mkdir -p work/reference/<ref>-src
curl -sL -A "Mozilla/5.0" -o work/reference/<ref>-src/source.mp4 "<og:video url>"
$K reference work/reference/<ref>-src/source.mp4 --name <ref>
```

`og:description` often holds the post caption; keep it for the brief. Instagram usually returns only a title and image here; fall through.

### 3. X: no-key mirror

```sh
curl -s "https://api.fxtwitter.com/<user>/status/<id>"
```

Passing: `tweet.media.videos[]` has a `url`. Pick the highest `height` that is 1920 or less, download it as in step 2, and measure the file. `tweet.text` is the post text.

### 4. The user's logged-in browser

When a browser tool is available (Claude in Chrome, Chrome DevTools), open the post in the user's own session, where they are already signed in. Dismiss a sign-up modal with its close button if one shows.

- Read the post caption and author from the page text.
- Look for a direct video URL: `document.querySelector('video')?.currentSrc`. An `https://...mp4` URL can be downloaded as in step 2. A `blob:` URL cannot (Instagram, Threads and Facebook stream through blobs), so fall through.
- Never type the user's password into a login form. If the session is logged out, ask the user to log in themselves.

Screenshots from the browser are not a reference: the kit measures cuts, motion and loudness from the video file.

### 5. Paid APIs (ask first)

Only when `$SCRAPECREATORS_API_KEY` or `$APIFY_API_TOKEN` is set. A non-interactive shell may not load the user's profile, so check through it before deciding the key is missing (`zsh -c 'source ~/.zshenv; test -n "$SCRAPECREATORS_API_KEY" && echo set'`). Never print the key.

Ask with AskUserQuestion before the call: what it costs (about $0.005 to $0.02 a post for ScrapeCreators, $1 to $5 per 1,000 results for Apify actors, 2026 prices) and that it is one call.

ScrapeCreators (endpoint paths can change; check its docs on first use):

```sh
curl -s "https://api.scrapecreators.com/v1/instagram/post?url=<encoded url>" -H "x-api-key: $SCRAPECREATORS_API_KEY"
curl -s "https://api.scrapecreators.com/v1/tiktok/video?url=<encoded url>"   -H "x-api-key: $SCRAPECREATORS_API_KEY"
curl -s "https://api.scrapecreators.com/v1/twitter/tweet?url=<encoded url>"  -H "x-api-key: $SCRAPECREATORS_API_KEY"
curl -s "https://api.scrapecreators.com/v1/linkedin/post?url=<encoded url>"  -H "x-api-key: $SCRAPECREATORS_API_KEY"
```

Apify (run an actor and get its rows in one call):

```sh
curl -s -X POST "https://api.apify.com/v2/acts/<actor>/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_API_TOKEN" -H "Content-Type: application/json" \
  -d '<input>'
```

| Platform | Apify actor | Input |
|---|---|---|
| Instagram | `apify~instagram-scraper` | `{"directUrls": ["<url>"], "resultsLimit": 1}` |
| TikTok | `clockworks~tiktok-scraper` | `{"postURLs": ["<url>"], "shouldDownloadVideos": true}` |
| X | `apify~twitter-scraper` (or a community equivalent) | `{"tweetUrls": ["<url>"], "maxItems": 1}` |
| LinkedIn | `johnvc~linkedin-posts-api` | `{"postUrls": ["<url>"]}` |

Actor inputs change; check the actor's page on first use.

Passing: the response has a video URL (a field like `video_url`, `videoUrl`, `video_versions[].url` or `videos[]`). Download it as in step 2 right away; these URLs expire within hours.

Setting up a key, for a user who wants one: sign up at scrapecreators.com or apify.com, then add `export SCRAPECREATORS_API_KEY="..."` (or `APIFY_API_TOKEN`) to their shell profile and open a new terminal. Suggest it only after free steps failed on the same platform more than once; never set it up for them unasked.

### 6. Wayback Machine

```sh
curl -s "https://archive.org/wayback/available?url=<encoded url>"
```

Passing: `archived_snapshots.closest.url` exists. Run step 2 against that URL. Recent posts are rarely archived, and archived pages often lack the video.

### 7. The user saves it

Ask the user to save the video themselves: the app's download or save button, or a screen recording of the post playing full screen with sound. Then:

```sh
$K reference <file> --name <ref>
```

A screen recording works. Crop out the phone's status bar if it shows, or note that the top band of the frames is not part of the reel.
