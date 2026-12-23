"""Compile Source.cpp, run it for a range of quanta, and save what it printed to docs/results.json.

Run from the repo root (about two minutes, uses ~700 MB of temporary disk):  python3 docs/study.py
"""
import collections
import datetime
import json
import pathlib
import platform
import re
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
QUANTA = [1, 2, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60]
TRACED = [1, 2, 5, 10, 20, 50]   # quanta whose first batch of five is kept slice by slice
SUMMARY = re.compile(
    r"window size = (\d+) and quantum time = (\d+)\n"
    r"Average Waiting Time = (\S+)\nAverage Turn-around Time = (\S+)\nAverage Context Switching = (\S+)")
SLICE = re.compile(r"At time = (\d+) With id = (\d+) and burst = (-?\d+)")


def run(exe, folder, window, quantum):
    """The program runs the given window, then window + 10, and so on below 100."""
    subprocess.run([exe], input=f"{window}\n{quantum}\n", text=True, cwd=folder,
                   check=True, stdout=subprocess.DEVNULL)
    return (folder / "Summary.txt").read_text()


def first_batch(folder, window, quantum):
    """The time slices of the first batch, read from the program's own step-by-step log."""
    log = (folder / f"window={window}, quantum={quantum}.txt").read_text()
    batch = log.split("======= New Batch at time = ")[1]
    return [{"pid": int(p), "end": int(t), "left": int(b)} for t, p, b in SLICE.findall(batch)]


def session(folder):
    """What a terminal shows for a short run: the output of real commands, kept line by line."""
    commands = {"run": "printf '80\\n10\\n' | ./round_robin", "summary": "grep -v == Summary.txt",
                "trace": "grep 'At time' window=80* | head -16"}
    return {name: {"command": c, "output": subprocess.run(c, shell=True, text=True, cwd=folder, check=True,
                                                         capture_output=True).stdout.splitlines()}
            for name, c in commands.items()}


def turnaround_with_handover(bursts, window, quantum):
    """What the average turnaround would be if an early finish freed the CPU at once (not in Source.cpp)."""
    clock = total = 0
    for i in range(0, len(bursts), window):
        queue = collections.deque(bursts[i:i + window])
        while queue:
            left = queue.popleft()
            clock += min(left, quantum)
            if left > quantum:
                queue.append(left - quantum)
            else:
                total += clock
    return total / len(bursts)


def main():
    bursts = [int(line.split()[1]) for line in (ROOT / "PF.txt").read_text().splitlines()[1:] if line.strip()]
    results, timelines = [], {}
    with tempfile.TemporaryDirectory() as tmp:
        folder = pathlib.Path(tmp)
        exe = folder / "round_robin"
        subprocess.run(["c++", "-O2", "-w", "-o", exe, ROOT / "Source.cpp"], check=True)
        (folder / "PF.txt").write_bytes((ROOT / "PF.txt").read_bytes())
        for q in QUANTA:
            for w, _, wait, turn, switches in SUMMARY.findall(run(exe, folder, 10, q)):
                results.append({"window": int(w), "quantum": q, "waiting": float(wait),
                                "turnaround": float(turn), "switches": float(switches)})
            print("quantum", q, "done")
        for q in TRACED:
            run(exe, folder, 5, q)
            timelines[q] = first_batch(folder, 5, q)
        run(exe, folder, 10, 10)
        first_ten = first_batch(folder, 10, 10)
        for log in folder.glob("window=*.txt"):
            log.unlink()   # the terminal session starts in a clean folder
        terminal = session(folder)

    counts = collections.Counter(bursts).values()

    # Each process needs ceil(burst / quantum) slices, whatever the window: check the program agrees.
    for r in results:
        expected = sum(-(-b // r["quantum"]) for b in bursts) / len(bursts)
        assert abs(r["switches"] - expected) < 1e-3, r

    (ROOT / "docs" / "results.json").write_text(json.dumps({
        "measured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "source": "Source.cpp and PF.txt, run by docs/study.py",
        "conditions": f"{platform.system()} {platform.machine()}, c++ -O2",
        "processes": len(bursts),
        "burst_min": min(bursts), "burst_max": max(bursts), "burst_mean": sum(bursts) / len(bursts),
        "first_ten_bursts": bursts[:10],
        "times_each_burst_occurs": [min(counts), max(counts)],
        "turnaround_with_handover_window_10": {q: turnaround_with_handover(bursts, 10, q) for q in QUANTA},
        "results": results,
        "timelines_window_5": timelines,
        "timeline_window_10_quantum_10": first_ten,
        "terminal": terminal,
    }, indent=1) + "\n")


if __name__ == "__main__":
    main()
