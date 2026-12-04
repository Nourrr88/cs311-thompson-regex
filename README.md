# Thompson-style regular expression search

CS311 Introduction to Theoretical Computer Science · Phase 2

A Python adaptation of Ken Thompson’s 1968 search method. It compiles a small regular expression to an epsilon-NFA and processes the text using current and next sets of active states. By default it searches for substrings. It does not use Python’s built-in regular expression engine except as an independent test oracle.

## Run it

Python 3.10 or later. There are no third-party dependencies, so no requirements.txt is needed. Run these from the repository folder:

```bash
python thompson_search.py "a(b|c)*d" "zzabccdzz"
python thompson_search.py "a(b|c)*d" "zzabxdzz"
python thompson_search.py "a(b|c)*d" "ad" --fullmatch
python -m unittest -v
```

On Windows, use `py` instead of `python` if that is how Python is installed.

Sample outputs, in the same order as the first three commands:

```json
{"matched": true, "end_offsets": [7], "mode": "search"}
{"matched": false, "end_offsets": [], "mode": "search"}
{"matched": true, "mode": "fullmatch"}
```

The search lists distinct matching **end offsets**. An end offset is the zero-based boundary immediately after a match, not the position of the last character. Empty matches can occur at boundary 0 and subsequent boundaries. It does not return all start/end pairs or captures. Use `--fullmatch` to test the whole input without restarting at later positions. Use `--` before positional arguments if a literal begins with a hyphen.

## Pattern syntax

Literals, grouping `( )`, alternation `|`, implicit concatenation, and Kleene star `*` are supported. The symbol `ε` and an empty pattern denote the empty string. Use a backslash to escape an operator as a literal. Empty alternatives and groups are errors; write an explicit `ε` instead. Write nested repetition with grouping, for example `(a*)*`. Character classes, wildcards, anchors, capturing groups, backreferences, and lookarounds are outside this project.

## Main functions

1. **tokenize:** validates the input and inserts an explicit internal concatenation token.
2. **to_postfix:** orders operators by precedence before compilation.
3. **compile_regex:** creates literal and epsilon fragments, then joins, splits, or loops them. The final fragment has a start and accepting state.
4. **epsilon_closure:** follows transitions that consume no character, with a visited set to terminate on loops.
5. **search_ends:** advances the current frontier across a character, computes its epsilon closure, and adds the initial frontier so a new match can begin at that boundary. It records the offset when the accept state is active.

For a compiled graph of `m` states with a bounded number of edges per state, the frontier work takes at most O(m) per input character. Auxiliary frontier and graph storage is O(m), excluding the input and reported offsets. Multiple paths reaching the same state at the same position need not be kept separately because all future transitions depend only on that state and the unread input.

## Differences from the paper

Thompson’s compiler generated IBM 7094 instructions and used machine-level runtime lists. This project uses a Python graph and deduplicated sets. It reports distinct end boundaries and does not recreate the paper’s machine-specific one-character delay in signaling a match. The project adds a whole-string mode for teaching and uses a deliberately small modern-style grammar. It does not emulate the historical computer or make performance claims about its implementation.

## Verification

`test_thompson.py` contains eight test methods for precedence, invalid syntax, epsilon cycles, escaped literals, overlapping matches, plus CLI and reference comparisons. The reference test checks 19 pattern choices on 121 input strings: 2,299 pairs for both full matching and every possible search-end offset. Expected example results are in `examples/cases.json`. Actual runs are in `examples/sample_session.txt`.

## Discussion demo

Run the positive and negative examples, then `python thompson_search.py "aba" "ababa"` to show overlapping ends at 3 and 5. Try `python thompson_search.py "(a*)*" "baa"` and explain why the epsilon closure terminates. Next, point out where search adds the start-state closure at each boundary and why whole-string mode does not. Finish by showing the tests and naming one difference from the original paper.

## Source

Ken Thompson. 1968. Programming Techniques: Regular Expression Search Algorithm. *Communications of the ACM* 11, 6, 419–422. [DOI](https://doi.org/10.1145/363347.363387) · [Paper scan](https://www.oilshell.org/archive/Thompson-1968.pdf).

Course requirements: [CS311 Project Description and Instructions](https://lms.iu.edu.eg/mod/resource/view.php?id=10449).

