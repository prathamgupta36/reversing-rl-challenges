#!/usr/bin/env python3
import json
import math
import sys
from pathlib import Path


PROJECT_JSON = Path("artifacts/unpack/project/project.json")

VAR_I = "4e6L`senD5|svVe6R3Pp"
VAR_FILE = "b(OQz_=0aP+45qbbR$;O"
VAR_PICK = "B[#+tK4j4{szcVx.y{Oy"
VAR_TMP = "5S.EvtAavQzH4n%B=[5?"
VAR_PAD = "mVXC${#m3DrBx^]8V9B7"
LIST_STAGE = "Ob7NZ-wVNV~SOQ26}pkG"
LIST_POW = "BYKMXj}HaGTQ}o*ovO]3"


def to_string(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        if math.isnan(value):
            return "NaN"
        if math.isinf(value):
            return "Infinity" if value > 0 else "-Infinity"
        if int(value) == value:
            return str(int(value))
        return f"{value:.15g}"
    if value is None:
        return ""
    return str(value)


def to_number(value):
    if isinstance(value, bool):
        return 1 if value else 0
    if isinstance(value, (int, float)):
        return value
    text = to_string(value).strip()
    if text == "":
        return 0
    try:
        return float(text)
    except ValueError:
        return 0


def is_numeric_like(value):
    if isinstance(value, bool):
        return True
    if isinstance(value, (int, float)):
        return True
    if not isinstance(value, str):
        return False
    text = value.strip()
    if text == "":
        return False
    try:
        float(text)
        return True
    except ValueError:
        return False


def scratch_div(a, b):
    a = to_number(a)
    b = to_number(b)
    if b == 0:
        if a == 0:
            return float("nan")
        return float("inf") if a > 0 else float("-inf")
    return a / b


def scratch_mod(a, b):
    a = to_number(a)
    b = to_number(b)
    if b == 0:
        return float("nan")
    return a % b


def scratch_round(x):
    x = to_number(x)
    if math.isnan(x) or math.isinf(x):
        return x
    return math.floor(x + 0.5)


class ScratchAnalyzer:
    def __init__(self, project_json: Path):
        with project_json.open("r", encoding="utf-8") as f:
            self.data = json.load(f)
        self.blocks = self.data["targets"][1]["blocks"]
        self.pow64 = [int(x) for x in self.data["targets"][1]["lists"][LIST_POW][1]]
        self.reset_runtime()

    def reset_runtime(self):
        self.env = {
            VAR_I: 0,
            VAR_FILE: "",
            VAR_PICK: "",
            VAR_TMP: 0,
            VAR_PAD: 0,
        }
        self.lists = {
            LIST_STAGE: [],
            LIST_POW: list(self.pow64),
        }
        self.current_backdrop = 1
        self.stable_cache = {}
        self.accessed_indices = []

    def input_children(self, inp):
        value = inp[1]
        if isinstance(value, str) and value in self.blocks:
            return [("block", value)]
        if isinstance(value, list):
            if value and value[0] == 12:
                return [("var", value[2])]
            return [("literal", inp)]
        return [("literal", inp)]

    def literal_value(self, inp):
        value = inp[1]
        if isinstance(value, list):
            if value and value[0] == 12:
                var_id = value[2]
                return self.env[var_id], (var_id != VAR_I)
            tag, raw = value[0], value[1]
            if tag in (4, 5, 6, 7, 8):
                return float(raw), True
            if tag == 10:
                return raw, True
        raise ValueError(f"Unsupported literal input: {inp!r}")

    def value_root(self, statement_id):
        inp = self.blocks[statement_id]["inputs"]["VALUE"]
        value = inp[1]
        if isinstance(value, str) and value in self.blocks:
            return value
        if isinstance(value, list) and len(value) >= 2 and isinstance(value[1], str) and value[1] in self.blocks:
            return value[1]
        return None

    def eval_input(self, inp):
        value = inp[1]
        if isinstance(value, str) and value in self.blocks:
            return self.eval_root(value)
        if isinstance(value, list):
            if value and value[0] == 12:
                return self.env[value[2]]
            tag, raw = value[0], value[1]
            if tag in (4, 5, 6, 7, 8):
                return float(raw)
            if tag == 10:
                return raw
        raise ValueError(f"Unsupported input: {inp!r}")

    def eval_root(self, root_id):
        stack = [(root_id, 0)]
        values = {}
        stable_local = {}

        while stack:
            block_id, state = stack.pop()
            if state == 0:
                if block_id in self.stable_cache:
                    values[block_id] = self.stable_cache[block_id]
                    stable_local[block_id] = True
                    continue
                stack.append((block_id, 1))
                for inp in self.blocks[block_id].get("inputs", {}).values():
                    for kind, child in self.input_children(inp):
                        if kind == "block" and child not in values:
                            stack.append((child, 0))
                continue

            block = self.blocks[block_id]
            opcode = block["opcode"]
            child_values = {}
            stable_flags = []

            for name, inp in block.get("inputs", {}).items():
                kind, child = self.input_children(inp)[0]
                if kind == "block":
                    child_values[name] = values[child]
                    stable_flags.append(stable_local.get(child, False))
                elif kind == "var":
                    child_values[name] = self.env[child]
                    stable_flags.append(child != VAR_I)
                else:
                    value, stable = self.literal_value(inp)
                    child_values[name] = value
                    stable_flags.append(stable)

            stable = all(stable_flags)

            if opcode == "operator_add":
                result = to_number(child_values["NUM1"]) + to_number(child_values["NUM2"])
            elif opcode == "operator_subtract":
                result = to_number(child_values["NUM1"]) - to_number(child_values["NUM2"])
            elif opcode == "operator_multiply":
                result = to_number(child_values["NUM1"]) * to_number(child_values["NUM2"])
            elif opcode == "operator_divide":
                result = scratch_div(child_values["NUM1"], child_values["NUM2"])
            elif opcode == "operator_mod":
                result = scratch_mod(child_values["NUM1"], child_values["NUM2"])
            elif opcode == "operator_round":
                result = scratch_round(child_values["NUM"])
            elif opcode == "operator_mathop":
                arg = to_number(child_values["NUM"])
                operator = block["fields"]["OPERATOR"][0]
                funcs = {
                    "abs": abs,
                    "floor": math.floor,
                    "ceiling": math.ceil,
                    "sqrt": math.sqrt,
                    "sin": lambda x: math.sin(math.radians(x)),
                    "cos": lambda x: math.cos(math.radians(x)),
                    "tan": lambda x: math.tan(math.radians(x)),
                    "asin": lambda x: math.degrees(math.asin(x)),
                    "acos": lambda x: math.degrees(math.acos(x)),
                    "atan": lambda x: math.degrees(math.atan(x)),
                    "ln": math.log,
                    "log": lambda x: math.log10(x),
                    "e ^": math.exp,
                    "10 ^": lambda x: 10 ** x,
                }
                result = funcs[operator](arg)
            elif opcode == "operator_join":
                result = to_string(child_values["STRING1"]) + to_string(child_values["STRING2"])
            elif opcode == "operator_length":
                result = len(to_string(child_values["STRING"]))
            elif opcode == "operator_letter_of":
                index = int(to_number(child_values["LETTER"]))
                text = to_string(child_values["STRING"])
                result = "" if index < 1 or index > len(text) else text[index - 1]
            elif opcode == "operator_equals":
                left = child_values["OPERAND1"]
                right = child_values["OPERAND2"]
                if is_numeric_like(left) and is_numeric_like(right):
                    result = to_number(left) == to_number(right)
                else:
                    result = to_string(left).lower() == to_string(right).lower()
            elif opcode == "operator_lt":
                left = child_values["OPERAND1"]
                right = child_values["OPERAND2"]
                if is_numeric_like(left) and is_numeric_like(right):
                    result = to_number(left) < to_number(right)
                else:
                    result = to_string(left).lower() < to_string(right).lower()
            elif opcode == "operator_gt":
                left = child_values["OPERAND1"]
                right = child_values["OPERAND2"]
                if is_numeric_like(left) and is_numeric_like(right):
                    result = to_number(left) > to_number(right)
                else:
                    result = to_string(left).lower() > to_string(right).lower()
            elif opcode == "operator_not":
                result = not (child_values["OPERAND"] if isinstance(child_values["OPERAND"], bool) else bool(child_values["OPERAND"]))
            elif opcode == "data_itemoflist":
                index = int(to_number(child_values["INDEX"]))
                list_id = block["fields"]["LIST"][1]
                self.accessed_indices.append((list_id, index))
                values_list = self.lists[list_id]
                result = "" if index < 1 or index > len(values_list) else values_list[index - 1]
            elif opcode == "data_lengthoflist":
                list_id = block["fields"]["LIST"][1]
                result = len(self.lists[list_id])
            elif opcode == "looks_backdropnumbername":
                mode = block["fields"]["NUMBER_NAME"][0]
                result = self.current_backdrop if mode == "number" else ""
                stable = False
            elif opcode == "argument_reporter_string_number":
                result = self.env[VAR_PICK]
            elif opcode == "files_showPickerAs":
                result = self.env[VAR_FILE]
            elif opcode == "files_menu_encoding":
                result = block["fields"]["encoding"][0]
            else:
                raise ValueError(f"Unhandled opcode in evaluator: {block_id} {opcode}")

            values[block_id] = result
            stable_local[block_id] = stable
            if stable:
                self.stable_cache[block_id] = result

        return values[root_id]

    def run_post_stage_with_dummy_data(self, list_len=6000):
        self.reset_runtime()
        self.lists[LIST_STAGE] = [0] * list_len

        # `U` initializes the accumulator to a constant; the earlier exploratory evaluator
        # already reduced it to 0, so avoid paying for that root again here.
        self.env[VAR_I] = 0
        print(f"initial_i={self.env[VAR_I]}", flush=True)

        steps = 0
        block_id = self.blocks["U"].get("next")
        while block_id and self.blocks[block_id]["opcode"] == "data_changevariableby":
            if steps < 10:
                print(f"enter step={steps + 1} stmt={block_id}", flush=True)
            root = self.value_root(block_id)
            delta = self.eval_root(root) if root else self.eval_input(self.blocks[block_id]["inputs"]["VALUE"])
            self.env[VAR_I] += delta
            steps += 1
            if steps % 100 == 0:
                print(
                    f"progress steps={steps} cache={len(self.stable_cache)} accesses={len(self.accessed_indices)}",
                    flush=True,
                )
            block_id = self.blocks[block_id].get("next")

        cond_input = self.blocks[block_id]["inputs"]["CONDITION"]
        cond_value = self.eval_root(cond_input[1]) if isinstance(cond_input[1], str) and cond_input[1] in self.blocks else self.eval_input(cond_input)
        return {
            "steps": steps,
            "final_i": self.env[VAR_I],
            "final_cond": cond_value,
            "accessed_indices": list(self.accessed_indices),
        }


def main():
    analyzer = ScratchAnalyzer(PROJECT_JSON)
    result = analyzer.run_post_stage_with_dummy_data()
    stage_indices = [idx for list_id, idx in result["accessed_indices"] if list_id == LIST_STAGE]
    print(f"steps={result['steps']}")
    print(f"final_i={result['final_i']}")
    print(f"final_cond={result['final_cond']}")
    print(f"stage_accesses={len(stage_indices)}")
    if stage_indices:
        uniq = sorted(set(stage_indices))
        print(f"min_idx={min(uniq)}")
        print(f"max_idx={max(uniq)}")
        print(f"unique_idx_count={len(uniq)}")
        print(f"first_120_unique={uniq[:120]}")


if __name__ == "__main__":
    sys.setrecursionlimit(2_000_000)
    main()
