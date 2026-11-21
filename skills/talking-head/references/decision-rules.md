# Decision Rules

1. If anything is about to be timed, do the A-cut first (§2.1).
2. If plates would hit the chin, ask the user before moving the footage (reframe up, zoom or shift). Without a yes, leave the video as shot and keep plates where they are: lower plates risk the Instagram UI (§2.2).
3. Never move, zoom, crop or shift the subject without the user's approval in this run.
4. If a silence is ≥ 0.6 s at -40 dB, cut it, keeping 0.1 s each side (S2).
5. If you cut audio, add a 12 ms fade so it doesn't click (S2).
6. If HyperFrames will seek a video, encode with `-g 30` (S2, §5).
7. If something was timed on the raw clip, remap with `R(t)` (S2).
8. If a plate enters or leaves, whoosh slightly before the motion; on a `power2.in` exit, near its end (S5.3).
9. If items appear in a run, one pop each, +1 semitone per item (§2.6).
10. If text types on screen, play typing (§2.7).
11. If you need captions, transcribe the normalized A-cut (S6).
12. If caption spacing looks wrong, keep scale 1.06 and gap 24 px; larger or tighter collapses (S6).
13. If you render, timestamp the filename; never overwrite (§2.8, §5).
14. If the reel needs a hook, use a separate recording, not a body clip (S10).
15. If hooks come from a separate file, match their loudness to the A-cut's measured value (S10.3).
16. If a cold open joins the body, wipe over the clip's last 0.18 s and shift by the clip length (§5).
17. If you swap a hook in a styled project, use `rehook_hf.py` (S10.5).
18. If there is a hook, show the card at frame 0 (S10.10).
19. If a graphic goes past x 80 to 940, narrow it; running low is OK, running wide is not (S10.10).
20. If building the cutout, mock first and get approval (S9.1).
21. If hook and body footage differ in head height, offset the cutout hook clip (S10.8).
22. If Remotion is used, HTML-unescape caption text (§5).
23. If you need plates alone, render one alpha `.mov` with `--variables '{"arollOpacity":0}' --format mov` and cut with `ffmpeg -ss … -t … -c copy` (S4, §5).
24. If the reel has title text (pinned card or title plate), it is fully visible at frame 0: no entrance animation on it, start at 0.
25. If title text would sit above y 220, move it down: that area is under the iPhone cutout and the Instagram header. If moving it down puts it on the head in any frame, tell the user with the numbers and ask: leave it over the head, one line, the bottom slot, or move the video. Never move the video without a yes.

