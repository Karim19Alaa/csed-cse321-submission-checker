"""Assignment 2, Q2 (Huffman compression with n-byte units).

  compress:    java -jar huffman_<id>.jar c <abs path of file> <n>
               -> creates <id>.<n>.<file name>.hc next to the file; prints the compression ratio and time
  decompress:  java -jar huffman_<id>.jar d <abs path of .hc file>
               -> creates extracted.<name of the .hc file without ".hc"> next to it; prints the time
               (e.g. 19016172.2.abc.exe.hc  ->  extracted.19016172.2.abc.exe)

Every test file is compressed and decompressed for every n in [params] n_values (or the test's own n_values).
Decompression runs after the original has been deleted, so it must work from the .hc file alone.
"""
import random
import re
import shutil


def first_diff(a, b):
    """Index of the first differing byte (or the shorter length); None when the files are identical."""
    with open(a, "rb") as fa, open(b, "rb") as fb:
        pos = 0
        while True:
            ca, cb = fa.read(65536), fb.read(65536)
            if ca != cb:
                for i, (x, y) in enumerate(zip(ca, cb)):
                    if x != y:
                        return pos + i
                return pos + min(len(ca), len(cb))
            if not ca:
                return None
            pos += len(ca)


def gen_dna(spec, dest):
    """A GenBank-flat-file-like text (headers + numbered, 10-base-grouped lowercase sequence lines), seeded."""
    kv = dict(line.split("=", 1) for line in spec.split() if "=" in line)
    size, r = int(kv.get("size", 1_000_000)), random.Random(int(kv.get("seed", 1)))
    total, rec = 0, 0
    with open(dest, "w") as f:
        while total < size:
            rec += 1
            n = r.randint(20_000, 120_000)
            seq = "".join(r.choices("acgt", (0.31, 0.19, 0.19, 0.31), k=n))
            parts = [f"LOCUS       SYN{rec:05d}   {n} bp    DNA     linear   BCT 01-JAN-2000\n",
                     f"DEFINITION  Synthetic bacterium strain {rec}, complete genome.\n",
                     f"ACCESSION   SYN{rec:05d}\nORIGIN\n"]
            for i in range(0, n, 60):
                parts.append(f"{i + 1:>9} " + " ".join(seq[i + j:i + j + 10] for j in range(0, 60, 10)) + "\n")
            parts.append("//\n")
            text = "".join(parts)
            f.write(text)
            total += len(text)


def check(ctx):
    wd, sid = ctx.workdir, ctx.student_id
    original = ctx.input_path
    name = original.name
    if original.suffix == ".gen":                          # a generated input (see tests_public/*.gen)
        original = wd / "genome.seq"
        gen_dna(ctx.input_path.read_text(), original)
        name = original.name
    size_in = original.stat().st_size

    ns = ctx.override.get("n_values", ctx.params.get("n_values", [1, 2, 3]))
    max_ratio = ctx.override.get("max_ratio")
    warns, ratios = [], []

    for n in ns:
        d = wd / f"n{n}"
        indir, rundir = d / "in", d / "run"
        indir.mkdir(parents=True); rundir.mkdir()
        src = indir / name
        shutil.copyfile(original, src)
        hc = indir / f"{sid}.{n}.{name}.hc"

        # ---- compress -------------------------------------------------------------------------------------
        r = ctx.run("c", str(src), str(n), cwd=rundir)
        if (bad := ctx.problem(r, f"compress (n={n})")):
            return bad
        if not hc.is_file():
            found = sorted(p.name for p in indir.iterdir() if p != src)
            return ("WA", f"compress (n={n}) must create '{hc.name}' next to the input"
                          + (f" (found: {', '.join(found)})" if found else " (no new file was created)"))
        out = r.stdout.decode("utf-8", "replace").lower()
        if not (re.search(r"ratio", out) and re.search(r"time", out) and re.search(r"\d", out)):
            warns.append("compress should print the compression ratio and the compression time")
        size_c = hc.stat().st_size
        ratio = size_c / size_in if size_in else None
        ratios.append(f"{ratio:.3f}" if ratio is not None else f"{size_c}B")

        # ---- decompress (original deleted: must work from the .hc file alone) -----------------------------
        src.unlink()
        r = ctx.run("d", str(hc), cwd=rundir)
        if (bad := ctx.problem(r, f"decompress (n={n})")):
            return bad
        restored = indir / ("extracted." + hc.name[:-3])
        if not restored.is_file():
            wrong = indir / f"extracted.{name}"
            if wrong.is_file():
                return ("WA", f"decompress (n={n}) created '{wrong.name}' but the expected name is '{restored.name}' "
                              f"(the .hc file's name without '.hc', prefixed with 'extracted.')")
            found = sorted(p.name for p in indir.iterdir() if p != hc)
            return ("WA", f"decompress (n={n}) must create '{restored.name}' next to the .hc file"
                          + (f" (found: {', '.join(found)})" if found else " (no new file was created)"))
        out = r.stdout.decode("utf-8", "replace").lower()
        if not (re.search(r"time", out) and re.search(r"\d", out)):
            warns.append("decompress should print the decompression time")
        pos = first_diff(original, restored)
        if pos is not None:
            return ("WA", f"n={n}: the extracted file differs from the original (first difference at byte {pos}; "
                          f"sizes {size_in} vs {restored.stat().st_size})")

        if n == 1 and max_ratio and ratio is not None and ratio > float(max_ratio):
            warns.append(f"n=1: compression ratio {ratio:.3f} is above {float(max_ratio):g}, which a Huffman code should beat on "
                         f"this file. Is the file really compressed? Is the header small?")
        shutil.rmtree(d, ignore_errors=True)               # keep the scratch folder small

    ctx.metrics[f"ratio(n={ns[0]}..{ns[-1]})"] = "/".join(ratios)
    if warns:
        return ("WARN", "; ".join(dict.fromkeys(warns)))
    return ("AC", "")
