#!/usr/bin/env python3

from __future__ import annotations

import argparse
from dataclasses import dataclass
from functools import lru_cache
from math import factorial
from pathlib import Path


def is_token(ch: str) -> bool:
    cp = ord(ch)
    return (
        0x4E00 <= cp <= 0x9FFF
        or 0x3200 <= cp <= 0x4DBF
        or 0x2E80 <= cp <= 0x2FDF
        or 0x2FF0 <= cp <= 0x303F
        or 0x31C0 <= cp <= 0x31EF
        or 0xF900 <= cp <= 0xFAFF
        or 0xFE30 <= cp <= 0xFE50
    )


@dataclass(frozen=True)
class Var:
    ident: int


@dataclass(frozen=True)
class Ref:
    name: str


@dataclass(frozen=True)
class Lam:
    ident: int
    body: "Expr"


@dataclass(frozen=True)
class App:
    fn: "Expr"
    arg: "Expr"


Expr = Var | Ref | Lam | App


class Parser:
    def __init__(self, tokens: list[str]) -> None:
        self.tokens = tokens
        self.index = 0
        self.scope: list[tuple[str, int]] = []
        self.next_ident = 1

    def peek(self) -> str | None:
        if self.index >= len(self.tokens):
            return None
        return self.tokens[self.index]

    def take(self) -> str:
        token = self.peek()
        if token is None:
            raise ValueError("unexpected EOF")
        self.index += 1
        return token

    def fresh_ident(self) -> int:
        ident = self.next_ident
        self.next_ident += 1
        return ident

    def parse_expr(self) -> Expr:
        return self.dispatch(self.take())

    def dispatch(self, token: str) -> Expr:
        if token == "以":
            return self.parse_lambda()
        if token == "为":
            return self.parse_application()
        for name, ident in reversed(self.scope):
            if name == token:
                return Var(ident)
        return Ref(token)

    def parse_lambda(self) -> Expr:
        token = self.take()
        if token == "而":
            return self.parse_expr()

        ident = self.fresh_ident()
        self.scope.append((token, ident))
        body = self.parse_lambda()
        self.scope.pop()
        return Lam(ident, body)

    def parse_application(self) -> Expr:
        left = self.parse_expr()
        while True:
            token = self.take()
            if token == "矣":
                return left
            if token == "于":
                return App(left, self.parse_application())
            left = App(left, self.dispatch(token))


def parse_definitions(text: str) -> dict[str, Expr]:
    tokens = [ch for ch in text if is_token(ch)]
    parser = Parser(tokens)
    definitions: dict[str, Expr] = {}

    while parser.peek() is not None:
        name = parser.take()
        expr = parser.parse_expr()
        if name not in definitions:
            definitions[name] = expr

    return definitions


def flatten_application(expr: Expr) -> list[Expr]:
    parts: list[Expr] = []
    while isinstance(expr, App):
        parts.append(expr.arg)
        expr = expr.fn
    parts.append(expr)
    parts.reverse()
    return parts


def decode_binary_literal(expr: Expr) -> int | None:
    parts = flatten_application(expr)
    if not parts or not isinstance(parts[0], Ref) or parts[0].name != "朝":
        return None

    names = [part.name for part in parts[1:] if isinstance(part, Ref)]
    if not names or names[-1] != "暮":
        raise ValueError("malformed literal")

    bits = names[:-1]
    return int("".join("1" if ch == "秋" else "0" for ch in reversed(bits)), 2)


def extract_flag_items(definitions: dict[str, Expr]) -> list[str]:
    items: list[str] = []
    node = definitions["旗"]

    while True:
        if not (
            isinstance(node, App)
            and isinstance(node.fn, App)
            and isinstance(node.fn.fn, Ref)
            and node.fn.fn.name == "双"
            and isinstance(node.fn.arg, App)
            and isinstance(node.fn.arg.fn, Ref)
            and node.fn.arg.fn.name == "有"
            and isinstance(node.fn.arg.arg, Ref)
        ):
            raise ValueError("unexpected 旗 structure")

        items.append(node.fn.arg.arg.name)
        if isinstance(node.arg, Ref) and node.arg.name == "完":
            return items
        node = node.arg


def build_numeric_evaluator(definitions: dict[str, Expr]):
    @lru_cache(maxsize=None)
    def eval_ref(name: str) -> int:
        expr = definitions[name]
        literal = decode_binary_literal(expr)
        if literal is not None:
            return literal

        parts = flatten_application(expr)
        if not parts or not isinstance(parts[0], Ref):
            raise ValueError(f"unsupported expression for {name}")

        op = parts[0].name
        args = [part.name for part in parts[1:] if isinstance(part, Ref)]

        if op == "合":
            return eval_ref(args[0]) + eval_ref(args[1])
        if op == "销":
            return eval_ref(args[0]) - eval_ref(args[1])
        if op == "次":
            return eval_ref(args[0]) * eval_ref(args[1])
        if op == "幂":
            return eval_ref(args[0]) ** eval_ref(args[1])
        if op == "阶":
            return factorial(eval_ref(args[0]))
        if op == "分":
            return eval_ref(args[0]) // eval_ref(args[1])

        raise ValueError(f"unsupported operator {op} in {name}")

    return eval_ref


def default_input_path() -> Path:
    candidates = [
        Path("flag_riddle.txt"),
        Path("work/flag_riddle.txt"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError("could not find flag_riddle.txt")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", nargs="?", type=Path, default=None)
    parser.add_argument("--flag-only", action="store_true")
    args = parser.parse_args()

    path = args.path if args.path is not None else default_input_path()
    definitions = parse_definitions(path.read_text(encoding="utf-8"))
    eval_ref = build_numeric_evaluator(definitions)

    items = extract_flag_items(definitions)
    output = "".join(chr(eval_ref(name)) for name in items)

    if args.flag_only:
        start = output.index("dice{")
        end = output.index("}", start) + 1
        print(output[start:end])
        return

    print(output)


if __name__ == "__main__":
    main()
