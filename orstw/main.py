# main.py
from orstw.solver import ProductionSolver
from orstw.heuristic_solver import HeuristicSolver
from orstw.testcase import TestCase


def solve_case(case_id):
    print(f"\nSolving test case {case_id}:")
    print("=" * 60)

    data = TestCase.get_sample_data(case_id)
    print(f"Problem size:")
    print(f"- Orders: {data['n_orders']}")
    print(f"- Periods: {data['n_periods']}")
    print(f"- Stations: {data['n_stations']}")
    print(f"- Products: {data['n_products']}")

    # Solve with exact solver
    print("\nExact Solver (MIP):")
    print("-" * 40)
    solver_obj = ProductionSolver(data)
    solver_obj.build_model()
    exact_solution = solver_obj.solve_model()

    if exact_solution:
        exact_solution.display()
    else:
        print("The exact solver could not find an optimal solution.")

    # Solve with heuristic
    print("\nHeuristic Solver:")
    print("-" * 40)
    heuristic_obj = HeuristicSolver(data)
    heuristic_solution = heuristic_obj.solve()

    if heuristic_solution:
        heuristic_solution.display()
    else:
        print("The heuristic solver could not find a feasible solution.")


def main():
    # Solve all available test cases
    for case_id in range(3):  # 0: small, 1: medium, 2: large
        try:
            solve_case(case_id)
        except Exception as e:
            print(f"Error solving case {case_id}: {str(e)}")


if __name__ == "__main__":
    main()
