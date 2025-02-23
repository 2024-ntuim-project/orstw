# main.py
from orstw.solver import ProductionSolver
from orstw.testcase import TestCase


def main():
    data = TestCase.get_sample_data()
    solver_obj = ProductionSolver(data)
    solver_obj.build_model()
    solution = solver_obj.solve_model()
    if solution:
        solution.display()
    else:
        print("The solver could not find an optimal solution.")


if __name__ == "__main__":
    main()
