# Weekproof

A weekly planning experiment for **aitrainingplan.app**. A watch sync arrives after the draft. Does the calendar still make sense?

**Try it in a minute** — [Download the standalone demo](https://raw.githubusercontent.com/GabStra/weekproof/main/index.html) (save as HTML and open in a browser). Or clone this repo and double-click `index.html`. The page replays the included model run offline. No API key, account or installation needed.

1. Inspect the plan and the Sunday sync warning.
2. Approve the week. Switch schedules and notice that export locks again, even if you switch back.
3. Approve the version you want and export a three-event calendar. No calendar is changed automatically.

![Weekly review with the blocked draft, three structured workouts and locked export](preview.jpg)

## What happened

A synthetic cyclist wants Monday intervals, one gym session and a long Saturday ride. Two separate local Qwen3.5-9B calls use different instructions and constrained outputs. Python owns the dates, durations and checks. The athlete owns the final decision.

| Stage | Monday | Wednesday | Saturday |
|---|---|---|---|
| Planner | Intervals · 35 min | Gym · 30 min | Ride · 60 min |
| After Sunday sync | **Blocked** | | |
| Reviewer | Gym · 30 min | Intervals · 35 min | Ride · 50 min |

The planner sees the initial history and picks from six structured sessions. A simulated late upload adds a completed Sunday interval ride. The demo rule disallows back-to-back interval days. A scheduling tool enumerates valid swaps and shorter alternatives. A fresh reviewer call sees the updated evidence and can choose one of four valid schedules or hold. It selected option 4, matching the prior 50-minute endurance ride. The candidate is checked again.

[Recorded run](trace.json) · [Synthetic input](athlete.json) · [Agent calls and tools](planner.py) · [Regression test](test_planner.py)

## Reproduce

Run `node test_calendar.js` for the export guard (Node 18+). Run `python3 -m unittest -v` with Python 3.10+ and no dependencies. For fresh inference, start a local llama.cpp server with a compatible Qwen3.5 9B GGUF and run the planner from this directory.

```sh
llama-server -m /path/to/Qwen3.5-9B-Q6_K.gguf --alias coach --host 127.0.0.1 --port 18874 -c 8192 --reasoning off --jinja
# In another terminal
python3 planner.py && python3 build.py
```

The example is intentionally narrow. It models three sessions in one week and uses synthetic data. It does not connect to a real account or provide individualized training advice.


## Failure replay

On the first run, the checker accepted Monday intervals despite the late Sunday ride. The function received updated history but initialized its set of hard days from scratch. The isolated test failed with an empty list of violations. Seeding the set from completed interval history fixed the boundary. To reproduce the earlier failure in a scratch copy, replace the initial assignment to `hard` in `check` with `hard = set()`, then rerun the Sunday test.

The approval is an in-memory UI guard tied to the exact session data. Changing the schedule or reloading clears it. For a live service, bind approval to the athlete, plan version and history revision on the server and check again at export. The example uses calendar dates, not a physiological model of recovery. No valid option or a reviewer hold stops generation. An earlier saved replay stays on disk if a new run fails.
