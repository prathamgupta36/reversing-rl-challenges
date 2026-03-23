#!/usr/bin/env python3
import math
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import spsolve

from solve_scratch import LIST_STAGE, PROJECT_JSON, ScratchAnalyzer


OUT_DIR = Path("artifacts/recovered")
OUT_BIN = OUT_DIR / "recovered.bin"


def nearest_int(value, *, tol=1e-9):
    rounded = int(round(float(value)))
    if abs(float(value) - rounded) > tol:
        raise ValueError(f"expected near-integer, got {value!r}")
    return rounded


class EquationExtractor:
    def __init__(self):
        self.analyzer = ScratchAnalyzer(PROJECT_JSON)
        self.analyzer.reset_runtime()
        self.analyzer.lists[LIST_STAGE] = [0] * 60000
        self.blocks = self.analyzer.blocks

        self.step_ids = []
        block_id = self.blocks["U"]["next"]
        while block_id and self.blocks[block_id]["opcode"] == "data_changevariableby":
            self.step_ids.append(block_id)
            block_id = self.blocks[block_id]["next"]
        self.n_vars = len(self.step_ids)

    @lru_cache(None)
    def contains_stage_list(self, block_id):
        block = self.blocks[block_id]
        if block["opcode"] == "data_itemoflist" and block["fields"]["LIST"][1] == LIST_STAGE:
            return True
        for inp in block.get("inputs", {}).values():
            value = inp[1]
            if isinstance(value, str) and value in self.blocks and self.contains_stage_list(value):
                return True
        return False

    def merge(self, left, right, sign=1):
        out = defaultdict(float)
        for key, value in left.items():
            out[key] += value
        for key, value in right.items():
            out[key] += sign * value
        return {key: value for key, value in out.items() if abs(value) > 1e-9}

    def affine_input(self, inp):
        value = inp[1]
        if isinstance(value, str) and value in self.blocks:
            return self.affine(value)
        if isinstance(value, list) and value and value[0] == 12:
            raise RuntimeError("unexpected variable dependence in equation extractor")
        return float(self.analyzer.eval_input(inp)), {}

    @lru_cache(None)
    def affine(self, block_id):
        if not self.contains_stage_list(block_id):
            return float(self.analyzer.eval_root(block_id)), {}

        block = self.blocks[block_id]
        opcode = block["opcode"]

        if opcode == "data_itemoflist":
            index = nearest_int(self.analyzer.eval_input(block["inputs"]["INDEX"]))
            return 0.0, {index: 1.0}

        if opcode in ("operator_add", "operator_subtract"):
            c1, m1 = self.affine_input(block["inputs"]["NUM1"])
            c2, m2 = self.affine_input(block["inputs"]["NUM2"])
            sign = 1 if opcode == "operator_add" else -1
            return (c1 + c2 if sign == 1 else c1 - c2), self.merge(m1, m2, sign)

        if opcode == "operator_multiply":
            c1, m1 = self.affine_input(block["inputs"]["NUM1"])
            c2, m2 = self.affine_input(block["inputs"]["NUM2"])
            if m1 and m2:
                raise RuntimeError(f"non-linear multiply at {block_id}")
            if m1:
                return c1 * c2, {key: value * c2 for key, value in m1.items()}
            if m2:
                return c1 * c2, {key: value * c1 for key, value in m2.items()}
            return c1 * c2, {}

        if opcode == "operator_divide":
            c1, m1 = self.affine_input(block["inputs"]["NUM1"])
            c2, m2 = self.affine_input(block["inputs"]["NUM2"])
            if m2:
                raise RuntimeError(f"non-linear divide at {block_id}")
            return c1 / c2, {key: value / c2 for key, value in m1.items()}

        if opcode == "operator_round":
            c, m = self.affine_input(block["inputs"]["NUM"])
            if m:
                raise RuntimeError(f"non-constant round at {block_id}")
            return float(round(c)), {}

        if opcode == "operator_mathop":
            opname = block["fields"]["OPERATOR"][0]
            c, m = self.affine_input(block["inputs"]["NUM"])
            if opname == "abs":
                if m:
                    raise RuntimeError(f"unexpected affine abs at {block_id}")
                return abs(c), {}
            if m:
                raise RuntimeError(f"non-constant mathop {opname} at {block_id}")
            return float(self.analyzer.eval_root(block_id)), {}

        raise RuntimeError(f"unsupported opcode in affine extractor: {block_id} {opcode}")

    def identify_row(self, indices):
        index_set = set(indices)
        for candidate in indices:
            prev1 = ((candidate - 2) % self.n_vars) + 1
            prev2 = ((candidate - 3) % self.n_vars) + 1
            if {candidate, prev1, prev2} == index_set:
                return candidate
        raise RuntimeError(f"could not identify cyclic row for indices {sorted(indices)}")

    def extract_rows(self):
        rows = [None] * (self.n_vars + 1)
        for step_num, block_id in enumerate(self.step_ids, 1):
            root_id = self.analyzer.value_root(block_id)
            root = self.blocks[root_id]
            if root["opcode"] != "operator_mathop" or root["fields"]["OPERATOR"][0] != "abs":
                raise RuntimeError(f"unexpected root shape at step {step_num}: {root_id}")
            inner_id = root["inputs"]["NUM"][1]
            inner = self.blocks[inner_id]
            if inner["opcode"] != "operator_subtract":
                raise RuntimeError(f"unexpected inner shape at step {step_num}: {inner_id}")

            const, coeffs = self.affine(inner_id)
            rhs = nearest_int(-const)
            int_coeffs = {key: nearest_int(value) for key, value in coeffs.items()}
            if len(int_coeffs) != 3:
                raise RuntimeError(f"step {step_num} expected 3 coefficients, got {int_coeffs}")

            n = self.identify_row(list(int_coeffs))
            prev1 = ((n - 2) % self.n_vars) + 1
            prev2 = ((n - 3) % self.n_vars) + 1
            row = (
                nearest_int(int_coeffs[n]),
                nearest_int(int_coeffs[prev1]),
                nearest_int(int_coeffs[prev2]),
                rhs,
                step_num,
            )
            if rows[n] is not None:
                raise RuntimeError(f"duplicate row for variable {n}")
            rows[n] = row

        missing = [idx for idx in range(1, self.n_vars + 1) if rows[idx] is None]
        if missing:
            raise RuntimeError(f"missing rows for indices: {missing[:20]}")
        return rows


def solve_transformed_bytes(rows):
    n = len(rows) - 1
    data = []
    row_idx = []
    col_idx = []
    rhs = np.zeros(n, dtype=np.float64)

    for row_num in range(1, n + 1):
        a, b, c, value, _step_num = rows[row_num]
        rhs[row_num - 1] = value
        triples = [
            (row_num, a),
            (((row_num - 2) % n) + 1, b),
            (((row_num - 3) % n) + 1, c),
        ]
        for col_num, coeff in triples:
            row_idx.append(row_num - 1)
            col_idx.append(col_num - 1)
            data.append(float(coeff))

    matrix = csr_matrix((data, (row_idx, col_idx)), shape=(n, n), dtype=np.float64)
    solution = spsolve(matrix, rhs)
    rounded = np.rint(solution).astype(np.int64)

    residual = matrix.dot(rounded.astype(np.float64)) - rhs
    max_residual = float(np.max(np.abs(residual)))
    if max_residual > 1e-6:
        raise RuntimeError(f"rounded solution does not satisfy system, max residual={max_residual}")

    if np.any(rounded < 0) or np.any(rounded > 255):
        bad = np.where((rounded < 0) | (rounded > 255))[0][:20]
        raise RuntimeError(f"transformed bytes out of range at positions {bad.tolist()}")

    return rounded.tolist()


def main():
    extractor = EquationExtractor()
    rows = extractor.extract_rows()
    transformed = solve_transformed_bytes(rows)

    original = bytes(((value - (idx + 1)) % 256) for idx, value in enumerate(transformed))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_BIN.write_bytes(original)

    print(f"recovered_bytes={len(original)}")
    print(f"output={OUT_BIN}")


if __name__ == "__main__":
    main()
