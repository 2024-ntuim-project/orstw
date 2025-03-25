# main.py
from orstw.solver import NewProductionSolverV1, NewProductionSolverV2
from orstw.testcase import NewTestcaseV1
from orstw.heuristic_solver import NewHeuristicSolverV1
import random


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


def main():
    random.seed(42)
    # Solve all available test cases
    for case_id in range(2):  # 0: small, 1: medium, 2: large
        solve_case(case_id)


if __name__ == "__main__":
    main()
