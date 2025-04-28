from orstw.testcase import NewTestcaseV2
from orstw.heuristic_solver import NewHeuristicSolverV2
from orstw.solver import NewProductionSolverV2Linear
import pandas as pd
import time
import os
from tqdm import tqdm
import sys
import random
import math

loop_cnt = 500


def stress_heuristic(case_id: int = 0, seq_id: int = 0, seed: int = 42):
    data = NewTestcaseV2.get_sample_data(case_id, seq_id)
    state = list(range(len(data["D"])))
    random.seed(seed)
    for _ in range(loop_cnt):
        random.shuffle(state)
        heuristic_solver_obj = NewHeuristicSolverV2(data)
        heuristic_solver_obj.build_model()
        heuristic_solution = heuristic_solver_obj.solve_model(sequence=state)
    return heuristic_solution.objective_value


def main():
    case_id = 4
    start_pos = 2
    end_pos = 100
    for seq_id in tqdm(
        range(start_pos, end_pos), desc=f"Generating case:{case_id}", file=sys.stdout
    ):
        stress_heuristic(case_id, seq_id)


if __name__ == "__main__":
    main()
