# interpreter-required

## Challenge Information

- Event: DiceCTF 2026
- Challenge: `interpreter-required`
- Author: `maxster`
- Category: Reverse Engineering
- Points: `189`
- Solves at solve time: `22`
- Description:

> I found this riddle in some ancient language, but I'm not sure what it means... (don't interpret the puzzle, it will OOM your computer)

## Files

- `interpreter`: stripped, statically linked ELF64 x86-64 executable
- `flag_riddle.txt`: the custom-language source program

## Flag

`dice{y0u_int3rpret3d_Th3_CJK_gr4mMaR_succ3ssfully}`

## Executive Summary

This challenge ships a custom interpreter plus a large source file written in a CJK-themed lambda-calculus-like language. The intended trap is in the challenge description itself: if you simply run the provided interpreter on the full puzzle, the reduction blows up and can exhaust memory.

The solution is to reverse the interpreter enough to understand:

1. how the parser turns the text into AST nodes,
2. what the evaluator is trying to normalize,
3. where the final output lives in the source program, and
4. which parts of the huge program can be simplified without doing full interpretation.

The key observation is that the final flag is stored in the definition named `旗` as a linked list of character-producing terms. Those character terms are not arbitrary lambda expressions in practice; they form an arithmetic DSL that can be evaluated statically. Once that is recognized, the flag can be recovered in milliseconds without touching the heavy interpreter path.

## Initial Triage

After unpacking the archive:

```bash
tar -xzf rev_interpreter-required.tar.gz -C work
file work/interpreter
python3 solve.py --flag-only
```

Basic binary properties:

- ELF 64-bit, x86-64
- statically linked
- stripped
- NX enabled
- no PIE
- no stack canary

Useful strings immediately stand out:

- `Expected filename as first arg`
- `Flag not found`
- `Confused`
- `Stack overflow`
- `Parse stack underflow`
- `Stack push/get mismatch`

These already suggest:

- the binary expects a filename, not stdin,
- it parses some language into an internal form,
- it manages its own parse/eval stack,
- and there is a special “flag” object somewhere in the input.

## Finding `main`

The entry point calls the real program logic at `0x402578`.

That function does the following:

1. validates the command-line arguments,
2. opens and parses the file passed as the first argument,
3. looks up a specific symbol needed for flag generation,
4. repeatedly evaluates terms until they stabilize,
5. converts reduced terms into output characters,
6. prints the final output and exits.

The important failure path is:

- if the required definition is missing, it prints `Flag not found` and exits.

That strongly hints that the source file contains a named symbol used as the final output root.

## Reconstructing the Runtime Model

The interpreter uses a small AST with three node kinds:

- `type 0`: atom / symbol reference
- `type 1`: abstraction
- `type 2`: application / pair-like node

The most relevant helper routines were:

- `0x40238b`: read and parse the source file
- `0x40225c`: expression dispatcher
- `0x4022de`: abstraction parser
- `0x402419`: application parser
- `0x4020d8`: deep-copy/substitution helper used by evaluation
- `0x402191`: one-step reducer / normalization helper
- `0x402494`: converts a reduced term into a numeric character value

There are also stack helpers around:

- `0x401d6e`: initialize parse stack
- `0x401de1`: push token
- `0x401ecf`: pop token
- `0x401f2e`: search backwards in the stack

## Grammar of the Ancient Language

By following the parser functions, the language grammar becomes clear:

- `以 ... 而 ...` introduces lambda abstractions
- `为 ...` introduces application chains
- `矣` terminates an application expression
- `于` creates a nested application on the right
- any other valid CJK token is treated as an identifier

For example:

```text
真以矛盾而为矛矣
假以矛盾而为盾矣
正以人而为人矣
```

These parse exactly like:

- `真 = λ矛. λ盾. 矛`
- `假 = λ矛. λ盾. 盾`
- `正 = λ人. 人`

So the language is a stylized lambda calculus with named macros.

## Why Running the Interpreter Is a Bad Idea

The file is not just a small lambda expression. It contains:

- many macro definitions,
- recursive combinations,
- huge higher-order terms,
- and a long chain of derived symbols near the end.

The supplied interpreter tries to normalize terms directly. On this input, that means repeated copying, substitution, and reduction across a massive term graph. The challenge author explicitly warns that doing so will OOM the machine, and the binary structure supports that warning.

So the right approach is not:

```bash
./work/interpreter work/flag_riddle.txt
```

The right approach is:

- parse and understand,
- identify the final output object,
- shortcut the heavy semantics.

## Important Semantic Building Blocks

A few early definitions establish the core combinators:

- `真`: true
- `假`: false
- `正`: identity
- `双`: pair constructor
- `有`: list head wrapper
- `无`: empty-like sentinel
- `完`: end marker

Some later definitions establish the arithmetic layer:

- `合`: addition
- `销`: subtraction
- `次`: multiplication
- `幂`: exponentiation
- `阶`: factorial
- `分`: integer division

And the numeric literals use a compact bit syntax:

- `朝 ... 暮`
- inside that form:
  - `春 = 0`
  - `秋 = 1`

The bits are effectively read little-endian from the term structure, so:

```text
朝春秋春秋暮
```

decodes to binary `1010`, which is decimal `10`.

## The Crucial Observation: `旗`

Near the end of the file there is a definition beginning with:

```text
㺍矣㺏为销㺇㺎, 矣旗为双为有㐀 ...
```

This is the breakthrough.

The symbol `旗` is the final output object. Statistically and structurally, it is:

- a linked list built out of `双`,
- where each element is wrapped in `有`,
- and the list terminates in `完`.

In other words, `旗` is a list of character terms.

Once I walked that list statically, the first decoded elements immediately produced:

```text
=== INTERPRETER REQUIRED ===
Calculating flag...
```

That confirmed the interpretation was correct.

## Shortcut: Evaluate Only the Numeric DSL

The final character-producing symbols do not require full lambda reduction.

Most of them are of the form:

- `朝 ... 暮` for literals, or
- `合 a b`
- `销 a b`
- `次 a b`
- `幂 a b`
- `阶 a`
- `分 a b`

where `a` and `b` are previously defined numeric symbols.

That means the entire flag can be extracted by:

1. parsing the source into a static AST,
2. keeping the first definition for each symbol,
3. traversing `旗` to collect character symbol names,
4. recursively evaluating those names as arithmetic expressions,
5. converting the resulting integers to Unicode characters.

This avoids the interpreter’s expensive beta-reduction entirely.

## Implemented Solver

I wrote a standalone solver in [`solve.py`](./solve.py):

- token filtering: lines 12-22
- parser and AST construction: lines 50-120
- application flattening and binary literal decoding: lines 123-144
- `旗` list extraction: lines 146-167
- numeric evaluator: lines 169-199
- CLI and output handling: lines 213-236

### Solver Usage

Print just the flag:

```bash
python3 solve.py --flag-only
```

Print the full recovered output:

```bash
python3 solve.py
```

## Full Solve Walkthrough

### 1. Parse the source without executing it

The solver first strips the input down to tokens recognized by the interpreter:

- CJK Unified Ideographs
- compatibility ideographs
- punctuation blocks used by the grammar

Then it reproduces the parser behavior:

- `以` starts lambda parsing,
- `为` starts application parsing,
- `于` nests the right-hand side,
- `矣` terminates the current application.

### 2. Store the first definition of each symbol

The source contains a long sequence of macro definitions. The interpreter uses a symbol table keyed by codepoint/token. For the solve path, only the first definition per symbol is needed to reconstruct the same macro graph the binary uses.

### 3. Walk `旗`

`旗` is a nested pair/list:

```text
双 (有 ch0) (双 (有 ch1) (双 (有 ch2) ... 完))
```

The solver walks this structure and extracts:

```text
[㐀, 㐁, 㐂, ...]
```

Each name corresponds to one output character.

### 4. Decode each character symbol

If the symbol is a literal:

- decode `朝/春/秋/暮` into an integer.

If the symbol is composite:

- recursively evaluate it using the arithmetic operators:
  - `合` -> `+`
  - `销` -> `-`
  - `次` -> `*`
  - `幂` -> `**`
  - `阶` -> factorial
  - `分` -> integer division

Memoization makes this fast even for the long character chain.

### 5. Convert to text and extract the flag

Joining all decoded characters yields:

```text
=== INTERPRETER REQUIRED ===
Calculating flag...



Thanks for playing!

旗子：
dice{y0u_int3rpret3d_Th3_CJK_gr4mMaR_succ3ssfully}
这是λ之道也！
```

The flag is then taken directly from that output.

## Verification

Local verification:

```bash
$ python3 solve.py --flag-only
dice{y0u_int3rpret3d_Th3_CJK_gr4mMaR_succ3ssfully}
```

And the full recovered output:

```bash
$ python3 solve.py

=== INTERPRETER REQUIRED ===
Calculating flag...



Thanks for playing!

旗子：
dice{y0u_int3rpret3d_Th3_CJK_gr4mMaR_succ3ssfully}
这是λ之道也！
```

## Takeaways

- The challenge looks like a custom-language interpreter problem, but the real goal is recognizing where to stop interpreting.
- Reversing the parser and the data model is enough to identify a much cheaper solve path.
- Once `旗` is recognized as a static list of character terms, the problem collapses from “full evaluator RE” into “evaluate a memoized arithmetic DAG”.
- The warning in the challenge description is literal and important.

## Final Flag

`dice{y0u_int3rpret3d_Th3_CJK_gr4mMaR_succ3ssfully}`
