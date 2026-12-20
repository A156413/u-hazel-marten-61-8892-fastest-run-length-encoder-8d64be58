"""Fastest Run-Length Encoder entry.

Reads the single input file in MAKEFUN_INPUT_DIR (default /input), which
holds one line of lowercase ASCII letters, and writes its run-length
encoding (aaabbc -> a3b2c1) to the matching .out file in
MAKEFUN_OUTPUT_DIR (default /output).

Speed notes (benchmarked locally against itertools.groupby, re.finditer,
re.sub and a "join with 1 then fix runs" variant): a plain loop over the
input bytes that appends one precomputed "letter+count" string per run
beat every other method on inputs with many short runs, which is most of
the test pack. The precomputed table covers counts up to 32, so the hot
loop never calls chr() or str() for a typical run. The one shape where
groupby wins big is a line made of a few very long runs (groupby counts
a run in C while the plain loop visits every byte), so a cheap sample
of a few positions routes that shape to groupby instead; the sample can
only affect speed, never the answer.
"""

import os

# TABLE[letter][count] == letter followed by count, for counts 0..32.
# Only rows for 'a'..'z' are built; indexing by the raw byte value keeps
# the hot loop free of arithmetic. The count strings are built once and
# shared by all 26 rows instead of calling str() 26 times per count,
# which roughly halves table construction time at import.
_COUNTS = [str(n) for n in range(33)]
TABLE = [None] * 97 + [[chr(k) + s for s in _COUNTS] for k in range(97, 123)]


def encode_plain(data):
    """Encode bytes with a tight loop, one table lookup per run.

    Iterates over ``data`` itself rather than ``data[1:]``: slicing
    copies all but one byte, which costs real time and memory on long
    lines. Starting ``count`` at 0 makes the first byte fall into the
    ``byte == prev`` branch, so the loop body stays unchanged.
    """
    out = []
    append = out.append
    table = TABLE
    prev = data[0]
    count = 0
    for byte in data:
        if byte == prev:
            count += 1
        else:
            if count < 33:
                append(table[prev][count])
            else:
                append(chr(prev) + str(count))
            prev = byte
            count = 1
    if count < 33:
        append(table[prev][count])
    else:
        append(chr(prev) + str(count))
    return "".join(out)


def encode_long_runs(data):
    """Encode bytes with itertools.groupby; best for a few huge runs."""
    from itertools import groupby

    table = TABLE
    parts = []
    append = parts.append
    for letter, group in groupby(data):
        count = len(list(group))
        if count < 33:
            append(table[letter][count])
        else:
            append(chr(letter) + str(count))
    return "".join(parts)


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(input_dir)[0]
    with open(os.path.join(input_dir, name), "rb") as handle:
        data = handle.read().rstrip(b"\r\n")

    if not data:
        answer = ""
    elif (
        len(data) > 10000
        and data[0] == data[-1] == data[len(data) // 2] == data[len(data) // 3]
    ):
        # Sampled positions all hold the same letter: the line is likely
        # one or a few very long runs, where groupby is far faster.
        answer = encode_long_runs(data)
    else:
        answer = encode_plain(data)

    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(output_dir, out_name), "wb") as handle:
        handle.write(answer.encode("ascii") + b"\n")


if __name__ == "__main__":
    main()
