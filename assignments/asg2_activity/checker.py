"""Assignment 2, Q1 (weighted activity selection).

The jar is run as   java -jar activity_<id>.jar <absolute path of input file>
and must create     <input name without extension>_<id>.out   in the directory of the input file,
containing one integer: the maximum total weight of a set of mutually-compatible activities.
"""
import re
import shutil

INT_RE = re.compile(r"^-?\d+$")


def check(ctx):
    wd = ctx.workdir
    indir, rundir = wd / "in", wd / "run"
    indir.mkdir(); rundir.mkdir()
    src = indir / ctx.input_path.name                      # the student never touches the original test file
    shutil.copyfile(ctx.input_path, src)
    out = indir / f"{src.stem}_{ctx.student_id}.out"

    soft = ctx.override.get("soft_limit_s")                # "slow" is only a warning for this test
    r = ctx.run(str(src), cwd=rundir)                      # cwd differs from the input dir: the output must go NEXT TO THE INPUT
    if r.status == "TLE" and soft:
        return ("WARN", f"did not finish within {ctx.time_limit:g}s on a large input. O(n^3) is accepted, "
                        f"but an O(n lg n) solution is encouraged (sort by finish time + binary search)")
    if (bad := ctx.problem(r, "run")):
        return bad

    if not out.is_file():
        others = sorted(p.name for p in indir.iterdir() if p != src)
        hint = f" (found: {', '.join(others)})" if others else ""
        return ("WA", f"expected the output file '{out.name}' next to the input file{hint}")

    got = out.read_text(errors="replace").split()
    want = ctx.expected_path.read_text().split()
    if len(got) != 1 or not INT_RE.match(got[0]):
        return ("PE", f"'{out.name}' must contain exactly one integer, got: {' '.join(got)[:60] or '(empty)'}")
    if got[0] != want[0]:
        return ("WA", f"expected {want[0]}, got {got[0]}")

    if soft and r.elapsed > float(soft):
        return ("WARN", f"correct, but took {r.elapsed:.1f}s (> {float(soft):g}s). Fine for an O(n^3) solution; "
                        f"a good O(n lg n) solution takes about a second on this input")
    return ("AC", "")
