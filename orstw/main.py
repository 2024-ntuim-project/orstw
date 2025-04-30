# main.py
from orstw.solver import NewProductionSolverV2
from orstw.testcase import NewTestcaseV1, NewTestcaseV2
from orstw.heuristic_solver import NewHeuristicSolverV1
import random
import pandas as pd
import time
from tqdm import tqdm
import os
import logging
import sys
import pickle

logging.basicConfig()
logging.getLogger().setLevel(logging.CRITICAL)


def solve_case(case_id):
    print(f"\nSolving test case {case_id}:")
    print("=" * 60)

    data = NewTestcaseV1.get_sample_data(case_id)
    print(f"Problem size:")
    print(f"- Orders: {data['n_orders']}")
    print(f"- Stations: {data['n_stations']}")

    # Solve with exact solver
    """
    print("\nExact Solver (MIP sorting problem):")
    print("-" * 40)
    solver_obj = NewProductionSolverV1(data)
    solver_obj.build_model()
    exact_solution = solver_obj.solve_model()

    if exact_solution:
        exact_solution.display()
    else:
        print("The exact solver could not find an optimal solution.")"
    """

    print("\nExact Solver (MIP distributing problem):")
    print("-" * 40)
    solver_obj = NewProductionSolverV2(data)
    solver_obj.build_model()
    exact_solution = solver_obj.solve_model()

    if exact_solution:
        exact_solution.display()
    else:
        print("The exact solver could not find an optimal solution.")

    satisfy_constraints = solver_obj.verify_solution()

    if satisfy_constraints:
        print("The solution satisfies all constraints.")
    else:
        print("The solution violates some constraints.")

    # Heuristic output
    heuristic_solver_obj = NewHeuristicSolverV1(data)
    heuristic_solver_obj.build_model()
    heuristic_solver_obj.solve_model()

    satisfy_constraints = heuristic_solver_obj.verify_solution(debug=True)

    if satisfy_constraints:
        print("The heuristic solution satisfies all constraints.")
    else:
        print("The heuristic solution violates some constraints.")


def solve_case_v2(case_id: int, seq_id: int = 0) -> tuple[float, float]:
    data = NewTestcaseV2.get_sample_data(case_id, seq_id)
    mip_solver_obj = NewProductionSolverV2(data)
    mip_solver_obj.build_model()
    mip_exact_solution = mip_solver_obj.solve_model()
    if not mip_exact_solution.optimal:
        logging.warning(
            f"Case {case_id} seq {seq_id}: MIP solver did not find an optimal solution in time."
        )

    save_file_path = os.path.join(
        os.path.dirname(__file__),
        "tmp",
        f"testcase_{case_id}_{seq_id}-mip_solution.pkl",
    )

    if not os.path.exists(os.path.dirname(save_file_path)):
        os.makedirs(os.path.dirname(save_file_path))

    with open(save_file_path, "wb") as f:
        pickle.dump(mip_exact_solution, f)

    assert mip_solver_obj.verify_solution()
    return mip_exact_solution.objective_value, mip_exact_solution.lower_bound


def main_v2():
    random.seed(30)
    mip_result_df = pd.DataFrame(
        columns=["case_id", "seq_id", "mip_obj_val", "mip_time"]
    )

    each_case_repeat = 200

    # Solve all available test cases
    for case_id in range(4, 9):
        if case_id == 1 or case_id == 2:
            # Skip case 1 and 2
            continue
        for seq_id in tqdm(
            range(each_case_repeat), desc=f"Processing case:{case_id}", file=sys.stdout
        ):
            start_time = time.time()
            mip_obj_val = solve_case_v2(case_id, seq_id)
            end_time = time.time()
            mip_result_df.loc[len(mip_result_df)] = {
                "case_id": case_id,
                "seq_id": seq_id,
                "mip_obj_val": mip_obj_val,
                "mip_time": end_time - start_time,
            }

        mip_result_df.to_csv(
            os.path.join(os.path.dirname(__file__), "mip_multithread_result.csv"),
            index=False,
        )


def batch_main_v2():
    random.seed(30)
    mip_result_df = pd.DataFrame(
        columns=["case_id", "seq_id", "mip_obj_val", "mip_time", "mip_lower_bound"]
    )

    each_case_repeat = 200
    batch_size = 10
    batch_cnt = int(each_case_repeat / batch_size)

    # Solve all available test cases
    for batch in range(batch_cnt):
        for case_id in range(9):
            if case_id == 1 or case_id == 2:
                # Skip case 1 and 2
                continue
            for seq_id in tqdm(
                range(batch * batch_size, (batch + 1) * batch_size),
                desc=f"Processing case:{case_id}",
                file=sys.stdout,
            ):
                start_time = time.time()
                (
                    mip_obj_val,
                    mip_lower_bound,
                ) = solve_case_v2(case_id, seq_id)
                end_time = time.time()
                mip_result_df.loc[len(mip_result_df)] = {
                    "case_id": case_id,
                    "seq_id": seq_id,
                    "mip_obj_val": mip_obj_val,
                    "mip_time": end_time - start_time,
                    "mip_lower_bound": mip_lower_bound,
                }

        mip_result_df.to_csv(
            os.path.join(os.path.dirname(__file__), "mip_multithread_result.csv"),
            index=False,
        )


def main():
    random.seed(42)
    # Solve all available test cases
    for case_id in range(3):  # 0: small, 1: medium, 2: large
        solve_case(case_id)


if __name__ == "__main__":
    batch_main_v2()
