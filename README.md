<h1>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/hero-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/assets/hero-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
  <img src="docs/assets/hero-light.svg" width="100%" alt="Round-robin CPU scheduler simulator. How long should a turn last? Six lanes show the same five processes sharing one CPU with time slices of 1, 2, 5, 10, 20 and 50. The turns needed fall from 156 to 5, while the time taken grows from 156 to 250, because a process that finishes early holds the CPU until its turn ends.">
</picture>
</h1>

A small C++ simulator that shares one CPU between 10,000 processes in turns, and measures what happens when each turn gets longer or more processes share the queue.

[See it](#see-it) · [Architecture](#architecture) · [The loop](#the-scheduling-loop) · [Under the hood](#under-the-hood) · [Quick start](#quick-start)

The picture above is drawn from the program's own log. The *time slice* (the program calls it the *quantum*) is the length of one turn. The *window* is how many processes share the queue at once.

## See it

**Longer turns mean fewer switches, but in this model they cost time.** Going from a time slice of 1 to 10 removes 89% of the switches and adds 15% to the average turnaround. The step from 10 to 20 costs about the same again and removes far fewer switches.

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/results-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/assets/results-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/results-dark.svg">
  <img src="docs/assets/results-light.svg" width="100%" alt="Two line charts against the time slice, for a window of 10. Turns per process fall from 30.1 at time slice 1 to 3.5 at 10 and 1.0 at 55. Average turnaround rises from 150 thousand to 173 thousand and 275 thousand time units. A dashed line near 150 thousand shows the turnaround if an early finish freed the CPU.">
</picture></p>

<sub>Averages over all 10,000 processes, window of 10. Times are simulated units, not seconds. The dashed line comes from a separate check in <a href="docs/study.py"><code>study.py</code></a>, not from the simulator.</sub>

**The window decides the wait.** It hardly changes anything else: from a window of 10 to 90, at a time slice of 10, turnaround grows by 0.3% and the number of switches not at all.

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/wait-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/assets/wait-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/wait-dark.svg">
  <img src="docs/assets/wait-light.svg" width="100%" alt="Heat map of average waiting time for 14 time slices and 9 windows. It grows from 193 with a window of 10 and a time slice of 1 to 2,668 with a window of 90 and a time slice of 60, and changes much more with the window than with the time slice.">
</picture></p>

**One batch, turn by turn.** P1 needs exactly one turn. P5 comes back for its last unit of work and keeps the CPU for nine more.

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/gantt-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/assets/gantt-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/gantt-dark.svg">
  <img src="docs/assets/gantt-light.svg" width="100%" alt="Timeline of the first ten processes with a window of 10 and a time slice of 10. Each takes a turn, waits while the others run, and comes back. P1 finishes first at 20 and P4 last at 330.">
</picture></p>

**A real run.** The program, then the averages it wrote. A wide screen also shows the first turns in its log.

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/terminal-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/assets/terminal-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/terminal-dark.svg">
  <img src="docs/assets/terminal-light.svg" width="100%" alt="Terminal showing the program run with a window of 80 and a time slice of 10, the averages it wrote to Summary.txt for windows 80 and 90, and the first turns in its log, such as: At time = 10 With id = 0 and burst = 36.">
</picture></p>

<sub>Output captured by <code>study.py</code> and drawn as a terminal window. <code>burst</code> is the work left; below zero means the process finished before its turn did.</sub>

## Architecture

One C++ file, one thread, no libraries beyond the standard one. A Python script runs it for every setting and keeps the results.

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/architecture-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/assets/architecture-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/architecture-dark.svg">
  <img src="docs/assets/architecture-light.svg" width="100%" alt="PF.txt, with 10,000 processes, and standard input feed the round_robin program. Inside, processes_array fills a linked-list Queue one window at a time. The main loop dequeues a process, runs one turn and enqueues it again if work is left. Three counter arrays are averaged into Summary.txt, and every turn goes to a log file. study.py reads both into results.json, which build_assets.py draws.">
</picture></p>

| Part | What it is |
|---|---|
| [`Process`](Source.cpp#L10-L28) | A process number, the CPU time it still needs, and a `link` to the next one |
| [`Queue`](Source.cpp#L34-L136) | First in, first out, as a linked list written from scratch |
| [`main()`](Source.cpp#L147-L287) | Loads the processes, then runs the scheduling loop once per window |
| [`calcuate_average()`](Source.cpp#L313-L319) | Turns each counter array into one average |
| [`study.py`](docs/study.py) | Compiles the program, runs 14 time slices, saves what it printed |

## The scheduling loop

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/flow-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/assets/flow-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/flow-dark.svg">
  <img src="docs/assets/flow-light.svg" width="100%" alt="Flow chart. Read PF.txt, the window and the quantum. While the window is under 100: open a log, then while processes are left, enqueue one window. While the queue is not empty: dequeue a process, count a switch, add the quantum to everyone still queued, subtract it from the burst and add it to the clock. If work is left, the process goes to the back of the queue; if not, its turnaround is recorded. Input is checked first: with a missing or broken PF.txt, or a window or time slice below 1, the program stops with a message.">
</picture></p>

## Under the hood

### The queue

`Queue` keeps a `head` and a `tail` pointer, so adding at the back and taking from the front are both O(1), however many processes wait. It copies each process into its own node. The original in `processes_array` keeps its full CPU time, ready for the next window.

```cpp
else {
    temp = new Process(p->PID,p->burst);
    tail->link = temp;
    tail = temp;
}
```

### How each number is measured

| Measure | How the program gets it |
|---|---|
| Switches | One more each time a process is given the CPU, the first time included |
| Waiting | After each turn, one full time slice for every process still in the queue |
| Turnaround | The clock when a process finishes; every process arrives at time 0 |

These three lines cause the main result. The clock moves by a full time slice, even when the process needed less:

```cpp
p->burst -= quantum_time;
time     += quantum_time;
if (p->burst > 0)
    q->enqueue(p);
```

<details>
<summary><b>What it costs to run</b></summary>

<br>

- **Turns.** A process with CPU time *b* needs ⌈*b* / time slice⌉ turns. For all 10,000 that is 300,735 turns at a time slice of 1 and 34,580 at 10.
- **Work per turn.** The scheduling itself is O(1). Counting the wait is not: [`waitingTimeCalculation`](Source.cpp#L109-L126) empties the queue into a second one and back again on every turn, so a turn costs O(window). The comment in the code says so: "Simple and highly ineffecient :)".
- **A cheaper way.** Storing the time each process joined the queue would make it O(1): the wait is the finish time, minus the joining time, minus the process's own turns.

</details>

<details>
<summary><b>The workload, and why every run gives the same answer</b></summary>

<br>

Nothing is random when the program runs. [`PF.txt`](PF.txt) is a fixed list: a count, then a process number and a CPU time on each line. The times run from 5 to 55 and average 30.07. They are spread almost evenly: each of the 51 values appears between 161 and 233 times. The program that generated the list is not in this repo.

A fixed input means that two runs can be compared directly, and that anyone can repeat the study and get the same table.

</details>

<details>
<summary><b>How the study and the pictures are made</b></summary>

<br>

- [`docs/study.py`](docs/study.py) uses only the Python standard library: `subprocess` compiles and runs the program, `re` reads its text output, and `json` saves it. It works in a temporary folder, because the logs are large: about 23 MB for the nine windows at a time slice of 10.
- [`docs/results.json`](docs/results.json) keeps all 126 averages, the turns behind the timelines, the terminal output, the date and the conditions.
- [`docs/assets/build_assets.py`](docs/assets/build_assets.py) draws every picture as SVG from that file. It stops if any text falls below a contrast of 4.5:1.

</details>

## Quick start

You need a C++ compiler. The compiler warns about an unnamed `typedef`; that is harmless.

```bash
git clone https://github.com/yrafique/round-robin-cpu-scheduler-simulator.git
cd round-robin-cpu-scheduler-simulator
c++ -O2 -o round_robin Source.cpp
printf '10\n10\n' | ./round_robin     # window 10, time slice 10
cat Summary.txt
```

```text
For window size = 10 and quantum time = 10
Average Waiting Time = 207.521
Average Turn-around Time = 172593
Average Context Switching = 3.458
```

The program repeats the run with windows of 20, 30 and so on, up to 90. Each run also writes a full log, such as `window=10, quantum=10.txt` (several megabytes).

To repeat the whole study and redraw the pictures (Python 3, no packages, about two minutes):

```bash
python3 docs/study.py
python3 docs/assets/build_assets.py
```

### Checks

[`docs/check.py`](docs/check.py) takes a few seconds. It gives the program 11 kinds of bad input, such as a missing `PF.txt` or a time slice of 0, and expects a clear message and an exit code of 1 each time. It also looks for memory errors and leaks in a valid run. The last run passed.

`docs/study.py` stops if any of the 126 switch counts differs from the exact answer, the CPU time divided by the time slice, rounded up. The last run passed, and gave the same 126 rows as the run before it. The turnaround and switch figures also match the tables in the original 2012 report, for the five time slices it covers.

## What the model leaves out

- **Early finish is not handed over.** A real scheduler gives the CPU to the next process as soon as one finishes. With that change the average turnaround stays near 150,000 at every time slice tested, so the rising curve comes from this model, not from round robin itself.
- **A switch is counted but costs nothing.** On real hardware each one takes time, which is the usual argument against a very short time slice.
- **Waiting starts at the window.** Time spent before a process enters the queue is in the turnaround figure, not in the waiting figure.
- **Everyone arrives at once.** There are no later arrivals, priorities or input/output.
- **Windows stop at 99.** A window of 100 or more runs nothing and leaves `Summary.txt` empty.

## Layout

```
Source.cpp                    the simulator
PF.txt                        the 10,000 processes
docs/study.py                 runs every setting and checks the switch counts
docs/check.py                 checks bad input, memory errors and leaks
docs/results.json             what the program printed
docs/assets/build_assets.py   draws the pictures; kit.py holds the colours and shapes
LICENSE                       MIT
```

## About

A two-person course project for Operating System Principles at Kuwait University, spring 2012, written by Yousef Rafique and Naser Al-Ibrahim and published here in 2022. The study script, results file and pictures were added in 2026.

## Licence

[MIT](LICENSE)
