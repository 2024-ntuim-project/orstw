# solution.py
class Solution:
    def __init__(self, objective_value):
        self.objective_value = objective_value
        self.values = []  # list of tuples: (variable name, value)
        self.deliveries = []  # list of tuples: (order, delivery period list)

    def display(self):
        print("Optimal objective value =", self.objective_value)
        for var, val in self.values:
            print(f"{var} = {val}")
        for order, delivery in self.deliveries:
            print(f"{order} delivered in period: {delivery}")
