"""Small Thompson-style regex compiler and two-frontier NFA search."""
import argparse
import json

EPSILON = "ε"
CONCAT = "<concat>"
LITERAL = "literal"
PREC = {"|": 1, CONCAT: 2}


def tokenize(pattern):
    """Return tokens and insert explicit concatenation where needed."""
    tokens = []
    expect_atom = True
    repeated = False
    balance = 0
    i = 0
    while i < len(pattern):
        char = pattern[i]
        i += 1
        if char == "\\":
            if i == len(pattern):
                raise ValueError("A backslash needs a following literal character")
            token = (LITERAL, pattern[i])
            i += 1
        elif char in "()|*":
            token = char
        elif char == EPSILON:
            token = EPSILON
        elif char in ".+?[]{}^$":
            raise ValueError(f"Unsupported operator {char!r}; escape it to match literally")
        else:
            token = (LITERAL, char)
        if token == "(" or token == EPSILON or isinstance(token, tuple):
            if not expect_atom:
                tokens.append(CONCAT)
            tokens.append(token)
            if token == "(":
                balance += 1
            expect_atom = token == "("
            repeated = False
        elif token == ")":
            if not balance or expect_atom:
                raise ValueError("Unmatched ')' or empty group")
            tokens.append(token)
            balance -= 1
            repeated = False
        elif token == "|":
            if expect_atom:
                raise ValueError("Alternation requires two expressions")
            tokens.append(token)
            expect_atom = True
            repeated = False
        elif token == "*":
            if expect_atom or repeated:
                raise ValueError("Star needs an operand; use parentheses for nested stars")
            tokens.append(token)
            repeated = True
    if balance:
        raise ValueError("Unclosed '('")
    if tokens and expect_atom:
        raise ValueError("Missing final expression")
    return tokens or [EPSILON]


def to_postfix(tokens):
    """Asterisk binds before concatenation, which binds before alternation."""
    output, operators = [], []
    for token in tokens:
        if isinstance(token, tuple) or token in {EPSILON, "*"}:
            output.append(token)
        elif token == "(":
            operators.append(token)
        elif token == ")":
            while operators[-1] != "(":
                output.append(operators.pop())
            operators.pop()
        else:
            while operators and operators[-1] != "(" and PREC[operators[-1]] >= PREC[token]:
                output.append(operators.pop())
            operators.append(token)
    output.extend(reversed(operators))
    return output


class NFA:
    def __init__(self):
        self.edges = []
        self.start = self.accept = -1

    def new_state(self):
        self.edges.append([])
        return len(self.edges) - 1

    def add(self, source, label, target):
        self.edges[source].append((label, target))

    def epsilon_closure(self, seeds):
        """Follow every no-input edge once per state, even with cycles."""
        seen = set(seeds)
        todo = list(seen)
        while todo:
            state = todo.pop()
            for label, target in self.edges[state]:
                if label is None and target not in seen:
                    seen.add(target)
                    todo.append(target)
        return seen

    def advance(self, active, char):
        moved = {target for state in active for label, target in self.edges[state] if label == char}
        return self.epsilon_closure(moved)

    def search_ends(self, text):
        """Return distinct end offsets (exclusive), including empty matches."""
        initial = self.epsilon_closure({self.start})
        active = initial
        ends = [0] if self.accept in active else []
        for end, char in enumerate(text, start=1):
            # A new attempt can begin at each boundary; older paths survive too.
            active = self.advance(active, char) | initial
            if self.accept in active:
                ends.append(end)
        return ends

    def fullmatch(self, text):
        """Membership is an extra demo: no restarting, and check at the end."""
        active = self.epsilon_closure({self.start})
        for char in text:
            active = self.advance(active, char)
            if not active:
                return False
        return self.accept in active


def compile_regex(pattern):
    """Build fragments with one start and one accepting endpoint each."""
    nfa = NFA()
    stack = []
    for token in to_postfix(tokenize(pattern)):
        if token == EPSILON or isinstance(token, tuple):
            start, end = nfa.new_state(), nfa.new_state()
            nfa.add(start, None if token == EPSILON else token[1], end)
            stack.append((start, end))
        elif token == CONCAT:
            right_start, right_end = stack.pop()
            left_start, left_end = stack.pop()
            nfa.add(left_end, None, right_start)
            stack.append((left_start, right_end))
        elif token == "|":
            right_start, right_end = stack.pop()
            left_start, left_end = stack.pop()
            start, end = nfa.new_state(), nfa.new_state()
            nfa.add(start, None, left_start)
            nfa.add(start, None, right_start)
            nfa.add(left_end, None, end)
            nfa.add(right_end, None, end)
            stack.append((start, end))
        elif token == "*":
            body_start, body_end = stack.pop()
            start, end = nfa.new_state(), nfa.new_state()
            nfa.add(start, None, end)  # Zero repetitions.
            nfa.add(start, None, body_start)
            nfa.add(body_end, None, body_start)
            nfa.add(body_end, None, end)
            stack.append((start, end))
    (nfa.start, nfa.accept), = stack
    return nfa


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pattern")
    parser.add_argument("text")
    parser.add_argument("--fullmatch", action="store_true", help="Match the whole input")
    args = parser.parse_args()
    try:
        nfa = compile_regex(args.pattern)
    except ValueError as error:
        parser.error(str(error))
    if args.fullmatch:
        result = {"matched": nfa.fullmatch(args.text), "mode": "fullmatch"}
    else:
        ends = nfa.search_ends(args.text)
        result = {"matched": bool(ends), "end_offsets": ends, "mode": "search"}
    print(json.dumps(result))


if __name__ == "__main__":
    main()

