<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
    <img src="docs/assets/hero-light.svg" width="760" alt="Round-Robin Scheduling: how long should each turn on the CPU last? A timeline shows five processes sharing one CPU in 17 turns of 10 time units.">
  </picture>
</p>

A small C++ simulator that shares one CPU between 10,000 processes in turns. It measures what happens when each turn (the *quantum*) gets longer, and when more processes share the queue at once (the *window*).

The picture above is the program's own log: the first five processes, a quantum of 10, time from left to right.

## The finding

**Longer turns mean fewer switches, but in this model they cost time.** A process that finishes early still holds the CPU until its turn ends, so a long quantum leaves the CPU idle.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/tradeoff-dark.svg">
    <img src="docs/assets/tradeoff-light.svg" width="680" alt="The same five processes with two quanta. Quantum 10: 17 slices, 170 time units, 14 idle. Quantum 50: 5 slices, 250 time units, 94 idle.">
  </picture>
</p>

Over all 10,000 processes, going from a quantum of 1 to 10 removes 89% of the switches and adds 15% to the average turnaround time. The next step, from 10 to 20, costs about the same again and removes far fewer switches.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/results-dark.svg">
    <img src="docs/assets/results-light.svg" width="680" alt="Two line charts against the quantum, window of 10. Switches per process fall from 30.1 at quantum 1 to 3.5 at 10 and 1.0 at 55. Average turnaround time rises from 150 thousand to 173 thousand and 275 thousand time units.">
  </picture>
</p>

The window works differently. It changes how long a process waits once it is in the queue, and almost nothing else (averages at a quantum of 10):

| Window | Wait | Turnaround | Switches |
|---:|---:|---:|---:|
| 10 | 208 | 172,593 | 3.458 |
| 50 | 1,129 | 172,822 | 3.458 |
| 90 | 2,047 | 173,056 | 3.458 |

Times are in simulated units, not seconds. All 126 combinations are in [`docs/results.json`](docs/results.json).

## How it works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/flow-dark.svg">
    <img src="docs/assets/flow-light.svg" width="680" alt="Jobs move from PF.txt into a queue that holds one window. The CPU runs one slice. A job with work left returns to the back of the queue; a finished job is logged. When the queue is empty the next window is loaded.">
  </picture>
</p>

- **`PF.txt`** holds the workload: a count, then a process number and a CPU time from 5 to 55 on each line.
- **The queue** is a linked list written from scratch. It takes one window of processes at a time.
- **The clock** moves forward by one full quantum per turn. That one rule causes the trade-off above.

## Run it

You need a C++ compiler. The compiler warns about an unnamed `typedef`; that is harmless.

```bash
c++ -O2 -o round_robin Source.cpp
printf '10\n10\n' | ./round_robin     # window 10, quantum 10
cat Summary.txt
```

```text
For window size = 10 and quantum time = 10
Average Waiting Time = 207.521
Average Turn-around Time = 172593
Average Context Switching = 3.458
```

The program repeats the run with windows of 20, 30 and so on, up to 90. Each run also writes a full log, such as
`window=10, quantum=10.txt` (several megabytes).

To repeat the whole study and redraw the pictures (Python 3, no packages, about a minute):

```bash
python3 docs/study.py
python3 docs/assets/build_assets.py
```

## What the model leaves out

- **Early finish is not handed over.** A real scheduler gives the CPU to the next process as soon as one finishes. With that change the average turnaround stays near 150,000 at every quantum tested, so the rising curve comes from this model, not from round robin itself.
- **A switch is counted but costs nothing.** On real hardware each one takes time, which is the usual argument against a very short quantum.
- **Waiting starts at the window.** Time spent before a process enters the queue is in the turnaround figure, not in the waiting figure.
- **Everyone arrives at once.** There are no later arrivals, priorities or input/output.

## Checks

`docs/study.py` stops if the switch counts differ from the exact answer, the burst divided by the quantum, rounded up. The turnaround and switch figures also match the tables in the original 2012 report, for the five quanta it covers.

## About

A two-person course project for Operating System Principles at Kuwait University, spring 2012, written by Yousef Rafique and a teammate and published here in 2022. The study script, results file and pictures were added in 2026.

There is no licence yet, because the code has two authors.
