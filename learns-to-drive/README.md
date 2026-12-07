# Let's Build It 19 · An AI that learns to drive

A car that learns to steer by riding along with a teacher. Plain Python, no installs,
56 lines, trained in under a second. The student's whole brain is six numbers.

## Run it

```bash
python drive.py
```

You should see:

```
before any lesson: crashed after 0.1 laps
brain: [-0.02, -0.19, -0.05, 0.28, 0.04, 0.05]
the road it learned on: 5 laps, no crash
a road it has never seen: 5 laps, no crash
the same road, backwards: 5 laps, no crash
```

## What is in it

| Part | In the code | What it does |
|---|---|---|
| 1. The road | `middle()`, `on_road()` | A wobbly ring. One function answers: is this point still on the road? |
| 2. The eyes | `see()` | Five looks. Each one answers: how far until the edge? |
| 3. The teacher | `teacher()` | It cheats: it knows the map and aims at the middle of the road. |
| 4. The student | `student()` | Six numbers. What it sees, times its numbers, is how hard it steers. |
| 5. One drive | `drive()` | In a lesson the teacher steers and the student guesses along: guess, compare, nudge. |

The six numbers are, in order: far right eye, front right, straight ahead, front left,
far left, and one that is always on. After the lesson two of them are big: front left
(0.28) and front right (-0.19). It worked out "turn toward the side with more room".
Nobody told it that.

## Break it

**1. A perfect teacher.** Set `WOBBLE = 0.0` and run it. The student crashes after
0.2 laps. A perfect driver never drifts, so the student never sees a mistake being fixed.
With the normal wobble it passed all three tests on 20 different seeds; with zero wobble
it crashed on all 20.

**2. Cover one eye.** After the lesson line, add `brain[1] = 0` (front right) and it
crashes at once. Try `brain[4] = 0` (far left) instead: five laps. It was never using that eye.

## Homework

Squeeze the road: set `HALF = 0.8`. It still laps the road it learned on and crashes
on the new one. Fix its eyes. Hint: look at how far each look steps, and how far it reaches.

## Honest notes

- This is called imitation learning (behaviour cloning). Real cars use cameras and a far
  bigger brain, and learn from hours of human driving. The idea is the same.
- The teacher's shaky hands matter. Learning only from perfect driving is a known
  weakness of this method.
- The road is a ring and the car has no brakes and no traffic. Those are future episodes.

Video: Runtime Explained on YouTube, playlist "Let's Build It".
