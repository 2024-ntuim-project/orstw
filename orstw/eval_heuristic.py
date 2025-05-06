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


def solve_case_with_simple_heuristic(case_id: int, seq_id: int = 0) -> float:
    # print(f"Processing case_id: {case_id}, seq_id: {seq_id}")
    data = NewTestcaseV2.get_sample_data(case_id, seq_id)
    heuristic_solver_obj = NewHeuristicSolverV2(data)
    heuristic_solver_obj.build_model()
    heuristic_solution = heuristic_solver_obj.solve_model()
    return heuristic_solution.objective_value


def solve_case_with_simulated_annealing(
    case_id: int, seq_id: int = 0, kmax=100, return_solution=False
) -> float:
    # print(f"Processing case_id: {case_id}, seq_id: {seq_id}")
    data = NewTestcaseV2.get_sample_data(case_id, seq_id)
    state = sorted(range(len(data["D"])), key=lambda x: data["D"][x])
    heuristic_solver_obj = NewHeuristicSolverV2(data)
    heuristic_solver_obj.build_model()
    heuristic_solution = heuristic_solver_obj.solve_model(sequence=state)
    energy = heuristic_solution.objective_value
    best_solution = heuristic_solution

    for k in range(kmax):
        # calculate temperture
        temp = kmax / (k + 1)

        new_state = state.copy()

        # Swap two random elements to create a new state

        i, j = random.sample(range(len(state)), 2)
        new_state[i], new_state[j] = new_state[j], new_state[i]

        heuristic_solver_obj = NewHeuristicSolverV2(data)
        heuristic_solver_obj.build_model()
        heuristic_solution = heuristic_solver_obj.solve_model(sequence=new_state)
        new_energy = heuristic_solution.objective_value

        # Calculate the energy difference
        delta_energy = new_energy - energy
        # Decide whether to accept the new state
        if delta_energy < 0:
            state = new_state
            energy = new_energy
            if new_energy < best_solution.objective_value:
                best_solution = heuristic_solution
        else:
            prob = math.exp(-delta_energy / temp)
            if random.random() < prob:
                state = new_state
                energy = new_energy
    if return_solution:
        return energy, best_solution
    else:
        return energy


def solve_case_with_lp_sort(
    case_id: int, seq_id: int = 0, return_solution=False
) -> float:
    # print(f"Processing case_id: {case_id}, seq_id: {seq_id}")
    data = NewTestcaseV2.get_sample_data(case_id, seq_id)
    linear_solver_obj = NewProductionSolverV2Linear(data)
    linear_solver_obj.build_model()
    linear_solution = linear_solver_obj.solve_model()
    assert linear_solver_obj.verify_solution()

    lp_sequence = []

    # for _t in range(data["n_periods"]):
    #    for _i in range(data["n_orders"]):
    #        if (
    #            _i not in lp_sequence
    #            and linear_solution.values.get(("c", _i, _t), 0) > 0.3
    #        ):
    #            lp_sequence.append(_i)

    for _i in range(data["n_orders"]):
        max_index = 0
        for _t in range(data["n_periods"]):
            if linear_solution.values.get(
                ("c", _i, _t), 0
            ) > linear_solution.values.get(("c", _i, max_index), 0):
                max_index = _t
        lp_sequence.append({"order": _i, "time": max_index})
    lp_sequence = sorted(lp_sequence, key=lambda d: d["time"])
    lp_sequence = list(map(lambda d: d["order"], lp_sequence))
    assert len(lp_sequence) == data["n_orders"]

    heuristic_solver_obj = NewHeuristicSolverV2(data)
    heuristic_solver_obj.build_model()
    heuristic_solution = heuristic_solver_obj.solve_model(sequence=lp_sequence)
    if return_solution:
        return heuristic_solution.objective_value, heuristic_solution
    else:
        return heuristic_solution.objective_value


def eval_main():
    random.seed(42)
    each_case_repeat = 50
    heuristic_result_df = pd.DataFrame(
        columns=[
            "case_id",
            "seq_id",
            "simple_heuristic_obj_val",
            "simple_heuristic_time",
            "simulated_annealing_obj_val",
            "simulated_annealing_time",
            "lp_sort_obj_val",
            "lp_sort_time",
        ]
    )

    for case_id in [8]:
        if case_id in [1, 2]:
            continue
        for seq_id in tqdm(range(each_case_repeat), desc=f"Processing case:{case_id}"):
            start_time = time.time()
            simple_heuristic_obj_val = solve_case_with_simple_heuristic(case_id, seq_id)
            end_time = time.time()
            simple_heuristic_time = end_time - start_time

            start_time = time.time()
            simulated_annealing_obj_val = solve_case_with_simulated_annealing(
                case_id, seq_id
            )
            end_time = time.time()
            simulated_annealing_time = end_time - start_time

            start_time = time.time()
            lp_sort_obj_val = solve_case_with_lp_sort(case_id, seq_id)
            end_time = time.time()
            lp_sort_time = end_time - start_time

            heuristic_result_df.loc[len(heuristic_result_df)] = {
                "case_id": case_id,
                "seq_id": seq_id,
                "simple_heuristic_obj_val": simple_heuristic_obj_val,
                "simple_heuristic_time": simple_heuristic_time,
                "simulated_annealing_obj_val": simulated_annealing_obj_val,
                "simulated_annealing_time": simulated_annealing_time,
                "lp_sort_obj_val": lp_sort_obj_val,
                "lp_sort_time": lp_sort_time,
            }

        heuristic_result_df.to_csv(
            os.path.join(os.path.dirname(__file__), "heuristic_times_result.csv"),
            index=False,
        )


if __name__ == "__main__":
    # Example usage
    eval_main()
