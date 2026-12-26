# Nirankari Auto

- One incoming MP3 produces exactly one Short using its full audio duration (minimum 30 seconds, maximum 3 minutes). Audio longer than 3 minutes is retained and the workflow stops without trimming; split it into parts or use the Long Sakhi workflow.
- Each Short uses one approved reference image for its entire duration; reference images 1-10 rotate in order.
- Shorts render 1080x1920 (9:16); Long videos render 1920x1080 (16:9).
- Long videos run Monday, Wednesday and Friday at 11:00 IST.
- All uploads are Unlisted. No public publishing or publishAt scheduling is enabled.
- Long Sakhi script writing uses the configured Gemini API key; Short text uses Cloudflare Workers AI. No paid OpenAI API is used.
- Cloudflare Workers AI is used for Long Sakhi story visuals and Short generation. If its free allocation is exhausted, the workflow stops; it does not switch to a paid image service.
- Long Sakhi now creates one AI-designed cast identity reference sheet from the story and supplies that same reference to every generated scene. This improves recurring-character continuity but cannot guarantee pixel-identical faces.
- Upload one Hindi narration MP3 of any duration to `incoming_long/`. Each Long workflow run selects the alphabetically first MP3, transcribes it locally with the free Whisper `small` model, and uses that transcript to build story-matched visuals. The rendered video duration follows the MP3 duration; there is no nine-minute minimum. No generated replacement narration is used.
- The original Long MP3 stays in `incoming_long/` if transcription, rendering, or upload fails. It is removed from `main` only after YouTube returns a confirmed video ID for the Unlisted upload. Only that exact processed MP3 is removed.
- The source MP3 is deleted only after YouTube returns a confirmed video ID.
- Keep existing YouTube secrets unchanged: YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN.
- Add CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN with Workers AI permissions if not already present.
- GitHub Actions and Cloudflare have account-specific quotas; zero cost cannot be guaranteed beyond the included free allocations.
- Daily Short cron: 00:00 UTC / 05:30 IST. Long cron: Mon/Wed/Fri 05:30 UTC / 11:00 IST.


## Free AI image generation

Short backgrounds and Long Sakhi story visuals use the community-run AI Horde image API through `horde_images.py`. The workflow uses the anonymous key by default; an optional `AI_HORDE_API_KEY` repository secret can be supplied for a registered free account with better queue priority. No paid image API or paid fallback is configured.

AI Horde relies on volunteer GPU workers. Anonymous jobs have the lowest priority and can wait or expire if compatible workers are unavailable. Image generation is therefore best-effort, not a guaranteed daily service. If generation fails, the source MP3 is retained and is not deleted. AI Horde may process prompts and images on volunteer machines; do not send private material.

Images are generated at a worker-compatible resolution (up to 1024px on the longest side) and resized locally to the required Short (1080x1920) or Long (1920x1080) frame. Upscaling does not add native image detail. AI Horde text-to-image does not guarantee identical character faces across Long scenes.

Long Sakhi images are generated at roughly 30-second intervals with a subtle Ken Burns-style zoom in the final 16:9 render. This keeps anonymous volunteer-worker queue demand more practical than generating a new image every few seconds.
