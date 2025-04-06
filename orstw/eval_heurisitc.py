from orstw.testcase import NewTestcaseV2
from orstw.heuristic_solver import NewHeuristicSolverV2
import pandas as pd
import time
import os
from tqdm import tqdm
import sys


def solve_case_with_heurisitc_v2(case_id: int, seq_id: int = 0) -> float:
    # print(f"Processing case_id: {case_id}, seq_id: {seq_id}")
    data = NewTestcaseV2.get_sample_data(case_id, seq_id)
    heuristic_solver_obj = NewHeuristicSolverV2(data)
    heuristic_solver_obj.build_model()
    mip_exact_solution = heuristic_solver_obj.solve_model()
    assert heuristic_solver_obj.verify_solution()
    return mip_exact_solution.objective_value


def eval_main():

    each_case_repeat = 200
    heurisitc_result_df = pd.DataFrame(
        columns=["case_id", "seq_id", "heurisitcV2_obj_val", "heurisitcV2_time"]
    )

    for case_id in range(9):
        for seq_id in tqdm(
            range(each_case_repeat), desc=f"Processing case:{case_id}", file=sys.stdout
        ):
            start_time = time.time()
            heuristic_obj_val = solve_case_with_heurisitc_v2(case_id, seq_id)
            end_time = time.time()
            heurisitc_result_df.loc[len(heurisitc_result_df)] = {
                "case_id": case_id,
                "seq_id": seq_id,
                "heurisitcV2_obj_val": heuristic_obj_val,
                "heurisitcV2_time": end_time - start_time,
            }
        heurisitc_result_df.to_csv(
            os.path.join(os.path.dirname(__file__), "heurisitc_result.csv"), index=False
        )


if __name__ == "__main__":
    # Example usage
    eval_main()
