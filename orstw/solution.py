# solution.py
class Solution:
    def __init__(self, objective_value: float):
        self.objective_value = objective_value
        self.values = {}  # dict to store variable values
        self.optimal = True  # flag to indicate if the solution is optimal
        self.lower_bound: float = 0.0  # lower bound for the solution

    def display(self):
        print("Optimal objective value =", self.objective_value)
        for key, val in self.values.items():
            print(f"{key} = {val}")

    def to_dict(self):
        return {
            "objective_value": self.objective_value,
            "values": self.values,
            "optimal": self.optimal,
        }
