# YouTube Automation Pipeline

**Author:** Muhammad Umer
**Status:** Working automation pack, CPU-only, tested locally (14/14 tests).

## Problem
Running a faceless documentary channel needs daily research, scripts,
thumbnails, SEO metadata, scheduling, and analytics — repetitive work that
should be a pipeline, not manual effort.

## Features
- Topic ranker using a priority queue (heap) with retention-based scoring
- Hook-first script builder (LLM API optional, template fallback)
- SEO builder: titles, descriptions, tags within platform limits
- Thumbnail generator (Pillow), quality gates that block bad uploads
- Scheduler for prime-time slots with daily upload-limit guard
- Official YouTube Data API uploader with duplicate protection
- Analytics feedback loop that re-weights topic scoring
- Runs on 8 GB RAM, no GPU: sequential ffmpeg renders, Docker limits included

## Tech
Python (OOP), ffmpeg, Pillow, PyYAML, edge-tts, YouTube Data API v3, Docker.

## Run
```bash
pip install -r requirements.txt
cp config.example.yaml config.yaml   # add your own channel settings
cp .env.example .env                 # add your own API key, never commit it
python -m yt_auto plan
python -m yt_auto run-daily
pytest tests/
```

## Honest status
Pipeline and tests work locally. Each user must supply their own YouTube
OAuth credentials and stock footage. No fake views/subs automation — official
API only, within platform limits.

---

# Independent YouTube Automation Pack

Faceless history documentary channel ki automation jo **baghair Muse ke**
chalti hai. Python OOP, free libraries, official YouTube Data API.
**Password, code, token kabhi share nahi karna.**

## Architecture

```
Research/Topics -> TopicRanker (priority queue, DSA heap)
                -> ScriptBuilder (hook structure, LLM API ya template)
                -> MediaPipeline (720p stock + TTS + ffmpeg CPU render)
                -> ThumbnailMaker (PIL, vintage/dark, 2-5 words)
                -> SeoBuilder (title/description/tags)
                -> QualityGates (fail = no upload)
                -> Scheduler (prime slots, 8/day limit guard)
                -> YouTubeUploader (Data API, publishAt, duplicate guard)
                -> AnalyticsLoop (CTR/retention se weights update)
```

## Daily batch (limit ke andar)

- **2 long videos:** 17:00 aur 23:00 PKT
  (17:00 = Germany 13:00, UK 12:00, America East 07:00;
   23:00 = Germany 19:00 shaam, UK 18:00, America East 13:00)
- **6 Shorts:** 04:00, 08:00, 12:00, 16:00, 20:00, 00:00 PKT (4 ghante gap)
- Total **8 uploads/day**. Naye channel ki daily limit takreeban yahi hai,
  limit se bahar nahi jana. Limit lage to system ruk jata hai, retry loop nahi.
- Audience: **UK, Germany, USA, Canada** (English narration + subtitles).

## Hardware: 8GB RAM, graphic card nahi

Pack isi laptop ke liye lightweight hai:

| Setting | Value |
|---|---|
| Render | CPU-only ffmpeg libx264, **preset veryfast**, threads 2 |
| Long video | **1280x720 (720p)**, stock footage bhi 720p download karo |
| Shorts | **720x1280** vertical |
| Parallel renders | **1** (ek waqt mein ek, queue se; 2 render = RAM swap, slow) |
| Memory limit | 4096 MB (config `hardware.memory_limit_mb`, Docker `mem_limit: 4g`) |
| Local AI model | **koi nahi** (script/TTS cloud API ya template mode) |
| Dependencies | sirf PyYAML, Pillow, google-api, edge-tts (halki) |

**Expected render time estimate (8GB RAM, no GPU, aam laptop CPU):**

- 10-minute long video 720p veryfast: **takreeban 8-18 minute** per video
  (CPU speed par depend karta hai; purana CPU ho to 25 minute tak)
- 40-second Short 720x1280: **takreeban 1-3 minute** per Short
- Poora daily batch (2 long + 6 Shorts) render: **takreeban 25-50 minute**
  ek ke baad ek. Raat ko queue chala kar chhod do, subah tayyar.
- Agar slow lage: config mein `render_preset: "ultrafast"` kar do
  (render tez, file bari, quality thodi kam). 1080p mat karo is laptop par.

## Setup (ek dafa)

1. Python 3.11+ aur ffmpeg install karo.
   `pip install -r requirements.txt`
2. `cp config.example.yaml config.yaml` aur channel name edit karo.
   `cp .env.example .env` — LLM key hai to dalo, nahi to khali chhodo
   (template mode free chalega).
3. **Apna YouTube OAuth (har banda apna):**
   - Apne Google account se Google Cloud Console mein project banao
   - YouTube Data API v3 enable karo
   - OAuth consent screen (External), apna email test user mein dalo
   - Desktop OAuth client banao, `client_secret.json` download karke
     `data/` folder mein rakho
   - `python tools_get_token.py` chalao, browser mein **apna account aur
     apna channel** select karke Allow karo
   - Token `data/youtube-token.json` mein save hoga. Share/commit kabhi nahi.
   - Channel ki phone verification bhi kar lo (custom thumbnails ke liye),
     apne number se, code khud dalna hai.
4. Stock clips: Pexels/Pixabay se licensed-free **720p** clips
   `data/stock/` mein rakho (har video ke liye alag clips, reuse nahi).

## Roz ka use

```bash
python -m yt_auto plan          # aaj ka batch, prime slots, audience times
python -m yt_auto run-daily     # topics rank, script, SEO, thumbnail, QC, queue
python -m yt_auto upload-queue  # queue upload/schedule (publishAt prime slot)
python -m yt_auto status        # channel, uploads, LLM mode, token check
```

Video files `data/videos/` mein render hone ke baad upload-queue chalao.
QC fail wali video queue mein nahi jati.

## Baghair Muse, khud bakhud (cron / Docker)

- Linux/Mac: `crontab.example` wali line `crontab -e` mein dalo.
- Windows: Task Scheduler mein daily 06:00 par
  `python -m yt_auto run-daily --upload` chalao.
- Docker: `docker compose up` (memory cap 4GB set hai).

## Quality rules (blind kaam nahi)

- Hook: pehle 3 sec sab se ajeeb true fact, koi welcome intro nahi
- Title 45-60 chars, pehle 40 mein number/stakes
- Thumbnail 2-5 words, title repeat nahi complete kare, proofread lazmi
- Full-motion real footage, cartoon/static photo nahi, clip reuse nahi
- Fake views/subs nahi, copyright audio nahi, logo copy nahi
- Pehla target: **1,000 subscribers + 4,000 watch hours** (monetization).
  Views/paisay ki guarantee koi nahi de sakta.

## Tests

```bash
python -m unittest discover tests -v
```