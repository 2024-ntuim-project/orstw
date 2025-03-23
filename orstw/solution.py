# solution.py
class Solution:
    def __init__(self, objective_value):
        self.objective_value = objective_value
        self.values = []  # list of tuples: (variable name, value)

    def display(self):
        print("Optimal objective value =", self.objective_value)
        for var, val in self.values:
            print(f"{var} = {val}")
