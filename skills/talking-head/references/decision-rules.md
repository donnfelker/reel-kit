# Decision Rules

1. If anything is about to be timed, do the A-cut first.
2. If plates would hit the chin, ask the user before moving the footage (reframe up, zoom or shift). Without a yes, leave the video as shot and keep plates where they are: lower plates risk the Instagram UI.
3. Never move, zoom, crop or shift the subject without the user's approval in this run.
4. If a pause is longer than 0.6 s (at -40 dB), shorten it to 0.6 s. Never remove a pause; shorter pauses stay as they are.
5. If you cut audio, add a 12 ms fade so it doesn't click.
6. If HyperFrames will seek a video, encode with `-g 30`.
7. If something was timed on the raw clip, remap with `R(t)`.
8. If a plate enters or leaves, whoosh slightly before the motion; on a `power2.in` exit, near its end.
9. If items appear in a run, one pop each, +1 semitone per item.
10. If text types on screen, play typing.
11. If you need captions, transcribe the normalized A-cut.
12. If caption spacing looks wrong, keep scale 1.06 and gap 24 px; larger or tighter collapses.
13. If you render, timestamp the filename; never overwrite.
14. If the reel needs a hook, use a separate recording, not a body clip.
15. If hooks come from a separate file, match their loudness to the A-cut's measured value.
16. If a cold open joins the body, wipe over the clip's last 0.18 s and shift by the clip length.
17. If you swap a hook in a styled project, use `rehook_hf.py`.
18. If there is a hook, show the card at frame 0.
19. If a graphic goes past x 80 to 940, narrow it; running low is OK, running wide is not.
20. If building the cutout, mock first and get approval.
21. If hook and body footage differ in head height, offset the cutout hook clip.
22. If the reel has title text (pinned card or title plate), it is fully visible at frame 0: no entrance animation on it, start at 0.
23. If title text would sit above y 220, move it down: that area is under the iPhone cutout and the Instagram header. If moving it down puts it on the head in any frame, tell the user with the numbers and ask: leave it over the head, one line, the bottom slot, or move the video. Never move the video without a yes.

