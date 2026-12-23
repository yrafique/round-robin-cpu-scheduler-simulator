"""Check that bad input stops the program with a message, and that a valid run is clean.

Run from the repo root (a few seconds, uses the address and undefined-behaviour sanitizers):  python3 docs/check.py
"""
import pathlib
import shutil
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
GOOD = (ROOT / "PF.txt").read_text()
CASES = [   # what is wrong, PF.txt, typed input, words the message must contain
    ("no PF.txt", None, "90\n10\n", "PF.txt is missing"),
    ("empty PF.txt", "", "90\n10\n", "PF.txt is missing"),
    ("PF.txt cut short", "3\n0 5\n1 5\n", "90\n10\n", "row 3"),
    ("process number out of range", "2\n0 5\n7 5\n", "90\n10\n", "row 2"),
    ("window 0", GOOD, "0\n10\n", "window size"),
    ("window -10", GOOD, "-10\n10\n", "window size"),
    ("window not a number", GOOD, "ten\n10\n", "window size"),
    ("time slice 0", GOOD, "90\n0\n", "quantum time"),
    ("time slice -1", GOOD, "90\n-1\n", "quantum time"),
    ("time slice not a number", GOOD, "90\nten\n", "quantum time"),
    ("no input", GOOD, "", "window size"),
]

with tempfile.TemporaryDirectory() as tmp:
    folder = pathlib.Path(tmp)
    subprocess.run(["c++", "-g", "-w", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-o", folder / "checked", ROOT / "Source.cpp"], check=True)
    pf, summary = folder / "PF.txt", folder / "Summary.txt"

    def run(typed, *command):
        return subprocess.run(command or [folder / "checked"], input=typed, text=True, cwd=folder, capture_output=True, timeout=120)

    for name, processes, typed, words in CASES:
        pf.unlink(missing_ok=True)
        if processes is not None:
            pf.write_text(processes)
        summary.write_text("kept")
        done = run(typed)
        assert done.returncode == 1 and words in done.stderr, (name, done.returncode, done.stderr)
        assert summary.read_text() == "kept" and not list(folder.glob("window=*")), name
        print("stops with a message:", name)

    pf.write_text(GOOD)
    done = run("90\n10\n")
    assert done.returncode == 0 and not done.stderr, done.stderr
    assert "Average Context Switching = 3.458" in summary.read_text()
    print("valid run: no sanitizer report")

    if shutil.which("leaks"):   # macOS; the sanitizer there cannot find leaks
        subprocess.run(["c++", "-g", "-w", "-o", folder / "plain", ROOT / "Source.cpp"], check=True)
        done = run("90\n10\n", "leaks", "--atExit", "--", folder / "plain")
        assert " 0 leaks for 0 total leaked bytes" in done.stdout, done.stdout[-2000:] + done.stderr
        print("valid run: 0 leaks")
