# Working on Hairline

Rules for any AI agent in this folder. They come from mistakes made on 2026-12-01 to 12-03.
Project state, design and measurements are in `HANDOFF.md`; read it first.

## Before you start

1. Read `HANDOFF.md` and list the folder. Another session may have built more than you think.
   (On 12-03 an agent didn't know a prototype and test tools already existed.)
2. Before saying a tool is missing, look properly: `which`, `brew list`, `mdfind -name`, and
   `~/Dev`. (An agent said VICE was not installed. It was, via brew and as a source build.)

## While working: show early, ask before polishing

3. **Show the first version that works, then stop and ask.** Give Rob the run command and one
   sentence on what to look for. Don't make it faster, smoother or prettier first.
   (On 12-03 an agent spent 37 minutes. The sketch was correct after about 20; the rest went
   on frame rate Rob never asked for, and he had to ask what the time had gone on.)
4. **Speak up every 10 to 15 minutes** or at each milestone: what works, what's next, how
   long it may take. Silence reads as stuck.
5. **Art before engineering.** This demo is judged on feeling. Make something Rob can judge,
   let him judge it, and only then fix performance for the parts that stay.
6. **Time-box helper tools.** If a helper script fails twice, use something simpler or say
   so. Don't debug tooling for long. (A VICE monitor reader took four rounds of fixes.)
7. Keep the task list current, and update `HANDOFF.md` when something is learned or decided,
   not only at the end.

## Sound

8. **Never play sound without saying so first.** Run VICE muted (`+sound -sounddev dummy`)
   for your own checks. When Rob should listen, give him the command and say it has sound.
9. You can't hear. Never call a sound good; describe what it is meant to do and let Rob judge.

## Honesty

10. Say what was run and what was not: muted or not, which build, what was compared.
11. Label numbers: measured, estimated, or copied from an earlier session.

## Checking your work

- Build: `tools/build_prg.sh --preview` (generator + ACME, writes `build/`).
- Pixels: run `python3 tools/gen_hairline.py --preview` first, then `python3 tools/shots.py 3 47 0.5` compares VICE screenshots with the
  preview frames. 0 wrong pixels is the bar. Ink is any non-black pixel. Differences only in the lower rows usually
  mean the screenshot was taken mid-frame.
- Speed: `python3 tools/vice_peek.py build/hairline.prg 0f 1100 cf00 cff9 cffe 484c` reads the
  per-step render counts (2 per step = every 25 Hz tick).
- Look at the result yourself (a screenshot or contact sheet) before reporting it.

## Shell and tool pitfalls (macOS)

- BSD `sed` has no `\b`. Use `perl -pi -e` for word-boundary edits.
- After editing a file with a shell command, read it again before using the Write tool.
- `timeout` is `gtimeout` from Homebrew. Foreground `sleep` may be blocked; wait inside a
  Python script or run in the background.
- To trim a video, cut the existing file (`ffmpeg -ss <t> -i in.mp4 ...`); do not rebuild it.
  (On 12-04 a trim Rob asked for took 26 minutes that way.) Always pass `-nostdin` to FFmpeg
  from scripts: without it, FFmpeg run in the background stops waiting for the keyboard. If
  FFmpeg's own `aac` encoder hangs, use `aac_at` (macOS).
- ACME: `LXA`, `TOP` and other undocumented opcode names can't be labels. `!if` can't use a symbol
  defined later in the file.

## Originality

- Our own graphics, music and code only. No fonts or assets from others, and nothing from
  La Linea (see `HANDOFF.md`, Originality).
- One agreed exception (Rob, 12-04): the disk loader is Sparkle 3 by Sparta/OMG (BSD-3), from
  `~/Dev/C64/Sparkle3`. Its licence must ship with the demo (`licenses/Sparkle-LICENSE.txt`) and
  it is credited as "loader by Sparta". Nothing else from Sparkle is copied into our code.
- Second exception (Rob, 12-04): the Claude Opus logo (Anthropic's trademark) may appear in the
  credits. Rob decided this; use only the file he provides, converted, not a redrawn copy.
