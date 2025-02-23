# solver.py
from ortools.linear_solver import pywraplp
from orstw.solution import Solution


class ProductionSolver:
    def __init__(self, data):
        self.data = data
        self.solver = pywraplp.Solver.CreateSolver("CBC")
        if not self.solver:
            raise Exception("Solver not found.")
        self.vars = {}

    def build_model(self):
        d = self.data
        solver = self.solver

        # Define index sets
        I = range(d["n_orders"])
        T = range(d["n_periods"])
        S = range(d["n_stations"])
        P = range(d["n_products"])
        self.sets = {"I": I, "T": T, "S": S, "P": P}

        # Decision Variables:
        # x[t,s,p]: production input
        self.x = {}
        for t in T:
            for s in S:
                for p in P:
                    self.x[t, s, p] = solver.NumVar(
                        0, solver.infinity(), f"x_{t}_{s}_{p}"
                    )

        # h_prev[t,s,p]: inventory at beginning of period
        self.h_prev = {}
        for t in T:
            for s in S:
                for p in P:
                    self.h_prev[t, s, p] = solver.NumVar(
                        0, solver.infinity(), f"hprev_{t}_{s}_{p}"
                    )

        # h_next[t,s,p]: inventory at end of period
        self.h_next = {}
        for t in T:
            for s in S:
                for p in P:
                    self.h_next[t, s, p] = solver.NumVar(
                        0, solver.infinity(), f"hnext_{t}_{s}_{p}"
                    )

        # y[t,s,p]: binary indicator for production
        self.y = {}
        for t in T:
            for s in S:
                for p in P:
                    self.y[t, s, p] = solver.IntVar(0, 1, f"y_{t}_{s}_{p}")

        # c[i,t]: binary variable indicating order delivery period
        self.c = {}
        for i in I:
            for t in T:
                self.c[i, t] = solver.IntVar(0, 1, f"c_{i}_{t}")

        # z[i] and w[i]: auxiliary variables for early/late delivery penalties
        self.z = {}
        self.w = {}
        for i in I:
            self.z[i] = solver.NumVar(0, solver.infinity(), f"z_{i}")
            self.w[i] = solver.NumVar(0, solver.infinity(), f"w_{i}")

        # Constraints:
        # (1) Inventory flow at stations (except last station)
        for t in T:
            for s in S:
                if s < d["n_stations"] - 1:
                    for p in P:
                        solver.Add(
                            self.h_next[t, s, p]
                            == self.h_prev[t, s, p]
                            + d["W"][(s, p)] * self.x[t, s, p]
                            - self.x[t, s + 1, p]
                        )

        # (2) Inventory flow at the last station
        last_s = d["n_stations"] - 1
        for t in T:
            for p in P:
                solver.Add(
                    self.h_next[t, last_s, p]
                    == self.h_prev[t, last_s, p]
                    + d["W"][(last_s, p)] * self.x[t, last_s, p]
                    - sum(d["R"][(i, p)] * self.c[i, t] for i in I)
                )

        # (3) Each order must be delivered in exactly one period.
        for i in I:
            solver.Add(sum(self.c[i, t] for t in T) == 1)

        # (4) Linking production to binary indicator.
        for t in T:
            for s in S:
                for p in P:
                    solver.Add(self.x[t, s, p] <= d["M_val"] * self.y[t, s, p])

        # (5) Capacity limits at each workstation.
        for t in T:
            for s in S:
                solver.Add(
                    sum(d["K"][(s, p)] * self.x[t, s, p] for p in P)
                    + sum(d["A"][s] * self.y[t, s, p] for p in P)
                    <= d["L"][s]
                )

        # (6) Inventory storage limits.
        for t in T:
            for s in S:
                solver.Add(sum(self.h_prev[t, s, p] for p in P) <= d["H"][s])

        # (7) Early delivery penalty.
        for i in I:
            solver.Add(self.z[i] >= d["D"][i] - sum(t * self.c[i, t] for t in T))

        # (8) Late delivery penalty.
        for i in I:
            solver.Add(self.w[i] >= sum(t * self.c[i, t] for t in T) - d["D"][i])

        # (9) Initial inventory constraint.
        t0 = 0
        for s in S:
            for p in P:
                solver.Add(self.h_prev[t0, s, p] == d["N"][(s, p)])

        # (10) Production cannot exceed available inventory from previous stage.
        for t in T:
            for s in S:
                if s >= 1:
                    for p in P:
                        solver.Add(self.x[t, s, p] <= self.h_prev[t, s - 1, p])

        # (11) Inventory flow between periods.
        for t in T:
            if t < d["n_periods"] - 1:
                for s in S:
                    for p in P:
                        solver.Add(self.h_prev[t + 1, s, p] == self.h_next[t, s, p])

        # Objective:
        objective = solver.Objective()
        for t in T:
            # For demonstration, minimize the delivery period of order 0.
            objective.SetCoefficient(self.c[0, t], t)
        for i in I:
            objective.SetCoefficient(self.z[i], d["alpha"] * d["P_penalty"][i])
            objective.SetCoefficient(self.w[i], d["beta"] * d["Q_penalty"][i])
        objective.SetMinimization()

    def solve_model(self):
        status = self.solver.Solve()
        if status == pywraplp.Solver.OPTIMAL:
            sol = Solution(self.solver.Objective().Value())
            I = self.sets["I"]
            T = self.sets["T"]
            S = self.sets["S"]
            P = self.sets["P"]

            for t in T:
                for s in S:
                    for p in P:
                        if self.x[t, s, p].solution_value() > 1e-6:
                            sol.values.append(
                                (f"x[{t},{s},{p}]", self.x[t, s, p].solution_value())
                            )
            for i in I:
                delivery = [t for t in T if self.c[i, t].solution_value() > 0.5]
                sol.deliveries.append((f"Order {i}", delivery))
            return sol
        else:
            return None
