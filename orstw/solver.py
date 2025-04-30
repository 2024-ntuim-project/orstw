# solver.py
from ortools.linear_solver import pywraplp
from orstw.solution import Solution


class ProductionSolver:
    def __init__(self, data):
        self.data = data
        self.solver = pywraplp.Solver.CreateSolver("GUROBI")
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


class NewProductionSolverV1(ProductionSolver):
    def __init__(self, data):
        super().__init__(data)

    def build_model(self):
        d = self.data
        solver = self.solver
        # Define index sets
        I = range(d["n_orders"])
        S = range(d["n_stations"])
        self.sets = {"I": I, "S": S}

        # Decision Variables:

        # c[i, s]: completion time of order i on stage s

        self.c = {}
        for i in I:
            for s in S:
                self.c[i, s] = solver.NumVar(0, solver.infinity(), f"c_{i}_{s}")

        # y[i, j, s]: binary indicator if order i precedes order j on stage s

        self.y = {}
        for i in I:
            for j in I:
                for s in S:
                    if i < j:
                        self.y[i, j, s] = solver.IntVar(0, 1, f"y_{i}_{j}_{s}")

        self.q = {}

        # q[i]: late delivery time of order i
        for i in I:
            self.q[i] = solver.NumVar(0, solver.infinity(), f"q_{i}")

        self.p = {}

        # p[i]: early delivery time of order i
        for i in I:
            self.p[i] = solver.NumVar(0, solver.infinity(), f"p_{i}")

        # Constraints:
        # (1) Ensure the completion time of each order on the first stage is not earkier than its processing time at the first stage
        for i in I:
            solver.Add(self.c[i, 0] >= d["R"][(i, 0)])

        # (2) Ensure the completion time of each order on the other stages is not earlier than its processing time at the stage plus the completion time of the previous stage
        for i in I:
            for s in S[:-1]:
                solver.Add(self.c[i, s + 1] >= (self.c[i, s] + d["R"][(i, s)]))

        # (3) Ensure only one order is processed at a time on each stage

        for i in I:
            for j in I:
                for s in S:
                    if i < j:
                        solver.Add(
                            self.c[i, s] - self.c[j, s] + d["M_val"] * self.y[i, j, s]
                            >= d["R"][(i, s)]
                        )
                        solver.Add(
                            self.c[i, s] - self.c[j, s] + d["M_val"] * self.y[i, j, s]
                            <= d["M_val"] - d["R"][(j, s)]
                        )

        # (4) Ensure early delivery time and late delivery time are calculated correctly

        for i in I:
            solver.Add(self.p[i] >= d["D"][i] - self.c[i, S[-1]])
            solver.Add(self.q[i] >= self.c[i, S[-1]] - d["D"][i])

        # Objective:
        objective = solver.Objective()

        for i in I:
            objective.SetCoefficient(self.p[i], d["P_penalty"][i] * d["alpha"])
            objective.SetCoefficient(self.q[i], d["Q_penalty"][i] * d["beta"])
        objective.SetMinimization()

    def solve_model(self):
        status = self.solver.Solve()
        if status == pywraplp.Solver.OPTIMAL:
            sol = Solution(self.solver.Objective().Value())
            I = self.sets["I"]
            S = self.sets["S"]

            for i in I:
                sol.values.append(
                    (
                        f"p[{i}], earliness in minutes of order[{i}]",
                        self.p[i].solution_value(),
                    )
                )
                sol.values.append(
                    (
                        f"q[{i}], lateness in minutes of order[{i}]",
                        self.q[i].solution_value(),
                    )
                )
            for i in I:
                for s in S:
                    sol.values.append(
                        (
                            f"c[{i},{s}] completion time of order[{i}] at stage[{s}]",
                            self.c[i, s].solution_value(),
                        )
                    )
            return sol
        else:
            return None


class NewProductionSolverV2(ProductionSolver):
    def __init__(self, data):
        self.solver = pywraplp.Solver.CreateSolver("GUROBI")
        if not self.solver:
            raise Exception("Solver not found.")
        self.data = data
        self.vars = {}

    def add_vars(self):
        d = self.data
        solver = self.solver
        # Define index sets
        I = range(d["n_orders"])
        S = range(d["n_stations"])
        T = range(d["n_periods"])
        self.sets = {"I": I, "S": S, "T": T}

        # Decision Variables:
        self.x = {}
        self.h_prev = {}
        self.h_next = {}
        self.y = {}
        self.c = {}
        self.p = {}
        self.q = {}

        for t in T:
            for s in S:
                for i in I:
                    self.x[t, s, i] = solver.NumVar(
                        0, solver.infinity(), f"x_{t}_{s}_{i}"
                    )
                    self.h_prev[t, s, i] = solver.NumVar(0, 1.0, f"h_prev_{t}_{s}_{i}")
                    self.h_next[t, s, i] = solver.NumVar(0, 1.0, f"h_next_{t}_{s}_{i}")
                    self.y[t, s, i] = solver.BoolVar(f"y_{t}_{s}_{i}")
        for i in I:
            for t in T:
                self.c[i, t] = solver.BoolVar(f"c_{i}_{t}")
            self.p[i] = solver.NumVar(0, solver.infinity(), f"z_{i}")
            self.q[i] = solver.NumVar(0, solver.infinity(), f"w_{i}")

    def add_constraints(self):
        d = self.data
        solver = self.solver
        # Define index sets
        I = range(d["n_orders"])
        S = range(d["n_stations"])
        T = range(d["n_periods"])

        # Constraints:
        # (1) Inventory flow at stations (except last station)
        for t in T:
            for s in S[:-1]:
                for i in I:
                    solver.Add(
                        self.h_next[t, s, i]
                        == self.h_prev[t, s, i]
                        + (self.x[t, s, i] / d["R"][(i, s)])
                        - (self.x[t, s + 1, i] / d["R"][(i, s + 1)])
                    )

        # (1.1) Exact amount of work put into
        for s in S:
            for i in I:
                solver.Add(sum([self.x[t, s, i] for t in T]) == d["R"][(i, s)])

        # (2) Inventory flow at the last station
        for t in T:
            for i in I:
                solver.Add(
                    self.h_next[t, S[-1], i]
                    == self.h_prev[t, S[-1], i]
                    + (self.x[t, S[-1], i] / d["R"][(i, S[-1])])
                    - 1.0 * self.c[i, t]
                )

        # (3) Each order must be delivered in exactly one period.
        for i in I:
            solver.Add(sum(self.c[i, t] for t in T) == 1)

        # (4) Linking production to binary indicator.

        for t in T:
            for s in S:
                for i in I:
                    solver.Add(self.x[t, s, i] <= d["M_val"] * self.y[t, s, i])

        # (5) Time limit for each station
        for t in T:
            for s in S:
                solver.Add(
                    sum(self.x[t, s, i] for i in I)
                    + sum(self.y[t, s, i] * d["A"][(i, s)] for i in I)
                    <= d["minute_per_period"]
                )

        # (6) Delivery earlyness and lateness calculation

        for i in I:
            delivery_time = (sum(t * self.c[i, t] for t in T)) * d["minute_per_period"]
            solver.Add(self.p[i] >= d["D"][i] - delivery_time)
            solver.Add(self.q[i] >= delivery_time - d["D"][i])

        # (7) Initial inventory constraint
        for s in S:
            for i in I:
                solver.Add(self.h_prev[0, s, i] == 0)

        # (8) Inventory flow between periods
        for t in T[:-1]:
            for s in S:
                for i in I:
                    self.solver.Add(self.h_prev[t + 1, s, i] == self.h_next[t, s, i])

        # (9) Delivery constraint, can't deliver before the order is completed
        for t in T:
            for s in S[:-1]:
                for i in I:
                    if d["delta"][s] == 1:
                        self.solver.Add(
                            (self.x[t, s + 1, i] / d["R"][(i, s + 1)])
                            <= self.h_prev[t, s, i]
                        )

        # (10) Storage limit

        for t in T:
            for g in range(len(d["machine_groups"])):
                self.solver.Add(
                    sum(
                        self.h_prev[t, s, i] * d["K"][(i, s)]
                        for s in d["machine_groups"][g]
                        for i in I
                    )
                    <= d["H"][g]
                )

    def set_objective(self):
        d = self.data
        I = range(d["n_orders"])

        # Objective:
        objective = self.solver.Objective()
        for i in I:
            objective.SetCoefficient(self.p[i], d["P_penalty"][i] * d["alpha"])
            objective.SetCoefficient(self.q[i], d["Q_penalty"][i] * d["beta"])
        objective.SetMinimization()

    def build_model(self):
        self.add_vars()
        self.add_constraints()
        self.set_objective()

    def solve_model(self, time_limit: int = 3600, thread_cnt: int = 1):
        self.solver.set_time_limit(time_limit * 1000)  # 1 hour time limit
        self.solver.SetSolverSpecificParametersAsString(f"Threads {thread_cnt}")

        status = self.solver.Solve()
        sol = Solution(self.solver.Objective().Value())
        if status != pywraplp.Solver.OPTIMAL:
            sol.optimal = False
        sol.lower_bound = self.solver.Objective().BestBound()
        I = self.sets["I"]
        S = self.sets["S"]
        T = self.sets["T"]

        for i in I:
            sol.values[("p", i)] = self.p[i].solution_value()
            sol.values[("q", i)] = self.q[i].solution_value()
            for t in T:
                if self.c[i, t].solution_value() > 1e-3:
                    sol.values[("c", i, t)] = self.c[i, t].solution_value()
        for t in T:
            for s in S:
                for i in I:
                    if self.x[t, s, i].solution_value() > 1e-3:
                        sol.values[("x", t, s, i)] = self.x[t, s, i].solution_value()
        return sol

    def verify_solution(self):
        return self.solver.VerifySolution(1e-4, True)


class NewProductionSolverV2Linear(NewProductionSolverV2):
    def __init__(self, data):
        self.solver = pywraplp.Solver.CreateSolver("GUROBI_LP")
        if not self.solver:
            raise Exception("Solver not found.")
        self.data = data
        self.vars = {}

    def add_vars(self):
        d = self.data
        solver = self.solver
        # Define index sets
        I = range(d["n_orders"])
        S = range(d["n_stations"])
        T = range(d["n_periods"])
        self.sets = {"I": I, "S": S, "T": T}

        # Decision Variables:
        self.x = {}
        self.h_prev = {}
        self.h_next = {}
        self.y = {}
        self.c = {}
        self.p = {}
        self.q = {}

        for t in T:
            for s in S:
                for i in I:
                    self.x[t, s, i] = solver.NumVar(
                        0, solver.infinity(), f"x_{t}_{s}_{i}"
                    )
                    self.h_prev[t, s, i] = solver.NumVar(0, 1.0, f"h_prev_{t}_{s}_{i}")
                    self.h_next[t, s, i] = solver.NumVar(0, 1.0, f"h_next_{t}_{s}_{i}")
                    self.y[t, s, i] = solver.NumVar(0, 1.0, f"y_{t}_{s}_{i}")
        for i in I:
            for t in T:
                self.c[i, t] = solver.NumVar(0, 1.0, f"c_{i}_{t}")
            self.p[i] = solver.NumVar(0, solver.infinity(), f"z_{i}")
            self.q[i] = solver.NumVar(0, solver.infinity(), f"w_{i}")

    def build_model(self):
        self.add_vars()
        self.add_constraints()
        self.set_objective()
