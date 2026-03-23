# skretch Writeup

## Challenge Info

- Name: `skretch`
- Author: `flocto`
- Category: `rev`
- Type: `dynamic`
- Value: `500`

Challenge prompt:

> If only I could lay my eyes on that flag, that beautiful flag, one more time.

Final flag:

```text
gigem{g00d_k1tty_4nd_thx_7hom4s}
```

## Overview

This challenge was a heavily obfuscated Scratch / TurboWarp project packed as a `.sb3` file and then compressed with `zstd`.

At a high level, the project does this:

1. Ask the user to pick a file.
2. Read that file as a data URL.
3. Strip off the `data:...;base64,` prefix.
4. Base64-decode the rest.
5. Apply a byte transform.
6. Run a very large verifier over the transformed bytes.
7. If the verifier passes, the chosen file is considered “flaggy”.

The key to solving it was realizing that the verifier was not an opaque hash at all. It was a giant system of linear equations hidden behind thousands of Scratch math blocks. Once I extracted those equations, I could solve them directly and reconstruct the exact file the challenge wanted. That file turned out to be a PNG containing the flag.

## Step 1: Initial Triage

The provided file in the directory was:

```text
skretch_FULL.sb3.zstd
```

The first thing to do in any reversing challenge is identify the real artifact format before trying to reason about the content.

I checked the file type:

```bash
file skretch_FULL.sb3.zstd
```

It was `Zstandard compressed data`.

Why this step mattered:

- `.sb3` is a Scratch project format.
- `.zstd` means the actual project was wrapped one extra time.
- Before analyzing logic, I needed the real project contents.

I decompressed it into:

```text
artifacts/unpack/skretch_FULL.sb3
```

That decompressed file was a ZIP archive, which is exactly what a Scratch `.sb3` file is internally.

Listing the ZIP contents showed only four files:

```text
927d672925e7b99f7813735c484c6922.svg
beaf987d503696840f625e7fedf704eb.svg
cd21514d0531fdffb22204e0ec5ed84a.svg
project.json
```

This is very normal for Scratch:

- `project.json` contains nearly all of the program logic.
- the `.svg` files are costumes / backdrops.

## Step 2: Scratch Project Structure

The next step was to inspect `project.json`, because that is where all Scratch blocks live.

After parsing the JSON, the project structure looked like this:

- Stage:
  - `0` blocks
  - `5` variables
  - `1` list
  - `64` costumes
- Sprite `contemplate the mysteries of life`:
  - `1,786,279` blocks
  - `1` list
  - only `2` top-level scripts

That immediately told me a few useful things:

1. The challenge logic was almost entirely concentrated in a single sprite.
2. The project was intentionally gigantic to make manual GUI inspection painful.
3. Since there were only two top-level scripts, the real execution flow was still tractable.

The sprite’s top-level blocks were:

- one `event_whenflagclicked`
- one `procedures_definition`

Why this mattered:

- a single event script usually means there is one clean entry point
- a single custom procedure usually means the author hid a major transformation there

## Step 3: Stage Backdrops Revealed the First Big Hint

The stage had `64` backdrops. Their names started with:

```text
A B C D E F G H I J ...
```

Inspecting the full set showed they matched the Base64 alphabet:

```text
A-Z a-z 0-9 + /
```

Even more interesting: they all pointed to the same blank SVG asset. So they were not visual content. They were a lookup table.

That was the first strong clue that the challenge was doing its own Base64 decoding inside Scratch.

Why this step mattered:

- 64 named backdrops in Base64 order is not accidental
- when a challenge gives you a custom alphabet table, you should assume encoding / decoding logic nearby

## Step 4: Understanding the Entry Script

I traced the `event_whenflagclicked` script and reconstructed its behavior.

The project uses the TurboWarp files extension:

- `files_showPickerAs`
- encoding set to `url`

That means the selected file is returned as a string like:

```text
data:image/png;base64,iVBORw0KGgo...
```

The event script then walked the string until it found the first comma, and copied everything after the comma into another variable.

In pseudocode, the front half of the script is:

```python
file_url = showPickerAs("url")
picked = file_url.split(",", 1)[1]
```

That means the verifier does **not** operate on raw file bytes directly. It operates on the Base64 payload inside the data URL.

Why this step mattered:

- I now knew what the user input actually was
- I knew I did not need to simulate browser behavior exactly
- I only needed to reconstruct the file whose Base64 payload satisfies the Scratch logic

## Step 5: Reconstructing the Custom Procedure

The single custom procedure was the Base64 decoder.

One of the sprite lists contained:

```text
[262144, 4096, 64, 1]
```

Those are:

```text
64^3, 64^2, 64^1, 64^0
```

So the custom procedure took four Base64 characters at a time, mapped them to numeric values, combined them into one 24-bit chunk, and extracted three bytes.

The way it mapped characters was very Scratch-like and very annoying:

- it switched stage backdrops
- the backdrop names encoded the Base64 alphabet
- it used backdrop number lookup to get the index

So semantically, the procedure was equivalent to:

```python
decoded = base64_decode(picked)
```

At this point the overall data flow looked like:

```python
file bytes
-> base64 in data URL
-> Scratch strips prefix
-> Scratch custom procedure decodes base64
-> decoded bytes go into a list
```

Why this step mattered:

- once the custom procedure was understood, there was no need to emulate it block by block forever
- the project’s “mystery file” was clearly something recoverable from the decoded byte list

## Step 6: The Post-Decode Byte Transform

Immediately after decoding, the event script ran a repeat loop over the byte list and updated each byte as:

```python
decoded[i] = (decoded[i] + i) % 256
```

with Scratch’s 1-based indexing.

So if I call the original decoded file bytes `b[i]`, then the verifier actually works on transformed bytes:

```python
x[i] = (b[i] + i) % 256
```

Why this mattered:

- if I solved for the verifier’s internal byte list directly, I would still need to invert this transform
- the inverse is easy:

```python
b[i] = (x[i] - i) % 256
```

## Step 7: The “Huge Checksum” Was the Real Target

After the byte transform, the challenge reset an accumulator variable to `0` and then executed `38,566` consecutive `change variable by` blocks.

Finally it checked:

```python
if accumulator == 0:
    say("Looks flaggy!")
else:
    say("Not sure I recognize it...")
```

At first glance this looked like a nightmare:

- hundreds of thousands of arithmetic blocks
- lots of joins, lengths, rounds, trig calls, etc.
- a `project.json` hundreds of megabytes long

So I built `solve_scratch.py`, an iterative Scratch expression evaluator, to answer a simpler question:

> What does each verifier statement actually depend on?

That script was useful because it let me execute subexpressions without using the Scratch GUI and observe list accesses.

## Step 8: A Subtle Parser Bug

The first version of my evaluator “hung” around the eighth verifier statement.

That turned out not to be because the verifier was too hard. It was because of a parsing mistake.

Scratch input arrays can contain literal strings like:

```json
[10, "?"]
```

Some of those literal strings happened to match actual block IDs elsewhere in the project, because Scratch block IDs are arbitrary strings.

My early parser incorrectly treated some literal strings as block references, which created fake cycles in the graph and made evaluation appear to recurse forever.

Fixing that bug was critical:

- only bare string IDs should be treated as child blocks
- literal `[10, "..."]` values must stay literal

Why this mattered:

- this was the difference between “the verifier is impossibly tangled” and “the verifier is analyzable”
- once fixed, the evaluator ran all `38,566` verifier statements cleanly

## Step 9: The Key Observation About the Verifier

With the evaluator fixed, I measured what each verifier statement read from the decoded-byte list.

The first several statements each accessed exactly three consecutive bytes. For example:

- step 1 used bytes `11835, 11834, 11833`
- step 2 used bytes `33239, 33238, 33237`
- step 3 used bytes `38191, 38190, 38189`

More importantly, every verifier root had the same outer shape:

```text
abs( something )
```

and the accumulator started at `0`, then added each of these terms, then checked whether the final result was still `0`.

That means every term must individually be zero.

This is the crucial simplification:

```python
acc = 0
for row in rows:
    acc += abs(expr(row))
assert acc == 0
```

Since `abs(...)` is never negative, the only way the final accumulator is `0` is if:

```python
expr(row) == 0
```

for every single row.

So the “checksum” was actually a giant conjunction of equations.

## Step 10: Linearizing the Expressions

I then wrote `recover_flag.py`.

The job of that script was:

1. walk each of the `38,566` verifier statements
2. strip off the outer `abs(...)`
3. symbolically reduce the inside to:

```text
a*x[n] + b*x[n-1] + c*x[n-2] - rhs
```

4. convert all rows into a matrix
5. solve the matrix

The important thing is that all the “fancy” Scratch operations around the verifier were smoke:

- `round`
- `sqrt`
- `tan`
- `join`
- `length`
- `mod`

They were only being used to generate constants and indices. The actual byte dependence was linear.

For example, one recovered row looked like:

```text
48*x[11833] + 146*x[11834] + 132*x[11835] = 50246
```

Another looked like:

```text
220*x[9345] + 80*x[9346] + 107*x[9347] = 61797
```

Every row had exactly three byte coefficients.

## Step 11: The System Was Cyclic

The equations were not arranged in file order. They were shuffled.

But each row could still be identified as a cyclic equation of the form:

```text
a*x[n] + b*x[n-1] + c*x[n-2] = rhs
```

with wraparound modulo `38,566`.

So `recover_flag.py` did two things:

1. extract the three referenced indices and coefficients
2. identify which one is the “current” index `n` by checking cyclic predecessor relationships

That let me place every equation into a canonical row number.

Why this mattered:

- without canonicalizing rows, I would have had a bag of shuffled local equations
- with canonical rows, I had a clean `N x N` linear system

## Step 12: Solving the Matrix

Once all rows were normalized, I built a sparse matrix with SciPy:

```python
matrix = csr_matrix(...)
solution = spsolve(matrix, rhs)
```

This produced all `38,566` transformed bytes.

Then I:

1. rounded to nearest integers
2. checked the residual to make sure the solution really satisfied the system
3. verified that all byte values were in `[0, 255]`

Finally, I inverted the earlier post-decode byte transform:

```python
original[i] = (transformed[i] - (i + 1)) % 256
```

That reconstructed the exact original file bytes expected by the challenge.

## Step 13: The Recovered File

The reconstructed file was written to:

```text
artifacts/recovered/recovered.bin
```

Running `file` on it showed:

```text
PNG image data, 300 x 300, 8-bit colormap, non-interlaced
```

So the “correct input file” for the challenge was literally a PNG image.

After renaming it to `recovered.png`, the image displayed a cat photo with the flag handwritten across it.

Recovered artifact:

```text
artifacts/recovered/recovered.png
```

## Step 14: Reading the Flag

The recovered PNG contained the flag text spread across three lines.

The first two lines were straightforward:

```text
gigem{g00d
_k1tty_4nd
```

The last line was slightly ambiguous because the handwriting made the first character of the final word look a lot like `T`.

The accepted flag was:

```text
gigem{g00d_k1tty_4nd_thx_7hom4s}
```

So the final word is:

```text
7hom4s
```

not:

```text
Thom4s
```

That ambiguity came from the handwritten style in the recovered image, not from the solver.

## Why This Solve Path Was the Right One

There were several possible directions:

### 1. Manually inspect the Scratch project in the GUI

I did not choose this because:

- `project.json` was enormous
- the sprite contained nearly `1.8 million` blocks
- the obfuscation was designed to punish visual inspection

### 2. Brute-force candidate files

I did not choose this because:

- the search space is enormous
- the verifier works on `38,566` bytes
- the structure clearly suggested a deterministic inversion was possible

### 3. Fully emulate every Scratch block forever

I partially did this with `solve_scratch.py`, but only as a discovery tool.

I did not use full emulation as the final solve because:

- once the verifier was recognized as linear, symbolic extraction was cleaner
- solving a sparse matrix is easier and more reliable than replaying millions of block evaluations repeatedly

### 4. Extract the equations and solve them directly

This was the best route because:

- the verifier reduced to linear constraints
- the system size matched the byte count exactly
- sparse linear algebra solved the problem in one shot

## Files Produced During the Solve

- `solve_scratch.py`
  - iterative Scratch evaluator used to understand the verifier
- `recover_flag.py`
  - symbolic extractor + sparse linear solver
- `artifacts/recovered/recovered.bin`
  - reconstructed file bytes
- `artifacts/recovered/recovered.png`
  - reconstructed PNG showing the flag

## Reproduction

If the unpacked artifacts already exist, the core solve is:

```bash
python3 recover_flag.py
file artifacts/recovered/recovered.bin
cp artifacts/recovered/recovered.bin artifacts/recovered/recovered.png
```

If starting from the original challenge file, the rough workflow is:

```bash
mkdir -p artifacts/unpack
zstd -d skretch_FULL.sb3.zstd -o artifacts/unpack/skretch_FULL.sb3
unzip -d artifacts/unpack/project artifacts/unpack/skretch_FULL.sb3
python3 recover_flag.py
cp artifacts/recovered/recovered.bin artifacts/recovered/recovered.png
```

Then open:

```text
artifacts/recovered/recovered.png
```

## Final Notes

This challenge is a good example of why giant visual obfuscation is often still vulnerable to structural analysis.

The project looked hostile because it had:

- millions of Scratch blocks
- weird trigonometry and string operations
- a custom decoder
- a long verifier chain

But the actual logic was much simpler:

- decode Base64
- apply a byte offset
- enforce a sparse linear system

Once that structure was exposed, the challenge collapsed from “impossible Scratch mess” into “recover bytes from equations”.

## Final Flag

```text
gigem{g00d_k1tty_4nd_thx_7hom4s}
```
