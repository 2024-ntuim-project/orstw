from orstw.solution import Solution
from orstw.solver import NewProductionSolverV2


class HeuristicSolver:
    def __init__(self, data):
        self.data = data
        self.inventory = {}  # (t,s,p) -> inventory level
        self.production = {}  # (t,s,p) -> production amount
        self.delivery_periods = {}  # i -> delivery period

    def solve(self):
        d = self.data
        T = range(d["n_periods"])
        S = range(d["n_stations"])
        P = range(d["n_products"])

        # Initialize inventory with initial values
        for t in T:
            for s in S:
                for p in P:
                    self.inventory[t, s, p] = 0.0
                    self.production[t, s, p] = 0.0

        # Set initial inventory
        for s in S:
            for p in P:
                self.inventory[0, s, p] = d["N"][(s, p)]

        # Sort orders by deadline
        I = range(d["n_orders"])
        orders = sorted([(i, d["D"][i]) for i in I], key=lambda x: x[1])

        # Try to schedule each order
        for i, deadline in orders:
            if not self._schedule_order(i, deadline):
                return None  # Infeasible solution

        return self._create_solution()

    def _schedule_order(self, order_i, deadline):
        """Schedule production for a single order"""
        d = self.data
        T = range(d["n_periods"])
        S = range(d["n_stations"])
        P = range(d["n_products"])

        # Try to schedule as late as possible but before deadline
        for t in range(min(deadline + 1, d["n_periods"]))[::-1]:
            # Check if we can produce and deliver in this period
            can_produce = True

            # Calculate required production at each station
            required_prod = {}
            for s in reversed(S):  # Start from last station
                for p in P:
                    if s == len(S) - 1:
                        # Last station needs to produce final product
                        required_prod[s, p] = d["R"][(order_i, p)]
                    else:
                        # Other stations need to produce input for next station
                        required_prod[s, p] = required_prod[s + 1, p] / d["W"][(s, p)]

            # Check capacity constraints and inventory
            for s in S:
                # Check station capacity
                station_load = sum(
                    d["K"][(s, p)] * required_prod[s, p]
                    for p in P
                    if (s, p) in required_prod
                )
                if station_load > d["L"][s]:
                    can_produce = False
                    break

                # Check inventory constraints
                for p in P:
                    if s > 0:  # Not first station
                        if self.inventory[t, s - 1, p] < required_prod[s, p]:
                            can_produce = False
                            break

            if can_produce:
                # Update production and inventory
                for s in S:
                    for p in P:
                        if (s, p) in required_prod:
                            self.production[t, s, p] += required_prod[s, p]

                            # Update inventory
                            if s == 0:  # First station
                                self.inventory[t, s, p] -= required_prod[s, p]
                            else:
                                self.inventory[t, s - 1, p] -= required_prod[s, p]

                            if t < d["n_periods"] - 1:  # Not last period
                                self.inventory[t + 1, s, p] += (
                                    d["W"][(s, p)] * required_prod[s, p]
                                    if s < len(S) - 1  # Not last station
                                    else 0
                                )

                self.delivery_periods[order_i] = t
                return True

        return False  # Could not schedule the order

    def _create_solution(self):
        """Create Solution object from the schedule"""
        sol = Solution(self._calculate_objective())

        # Add production values
        for (t, s, p), val in self.production.items():
            if val > 1e-6:
                sol.values.append((f"x[{t},{s},{p}]", val))

        # Add delivery periods
        for i, t in self.delivery_periods.items():
            sol.deliveries.append((f"Order {i}", [t]))

        return sol

    def _calculate_objective(self):
        """Calculate objective value"""
        d = self.data
        obj_val = 0

        # Calculate delivery costs (early/late penalties)
        for i, actual_t in self.delivery_periods.items():
            due_t = d["D"][i]
            if actual_t < due_t:
                # Early delivery penalty
                obj_val += d["alpha"] * d["P_penalty"][i] * (due_t - actual_t)
            elif actual_t > due_t:
                # Late delivery penalty
                obj_val += d["beta"] * d["Q_penalty"][i] * (actual_t - due_t)

        return obj_val


class NewHeuristicSolverV1(NewProductionSolverV2):
    def __init__(self, data):
        super().__init__(data)

    def build_model(self):
        d = self.data
        I = range(d["n_orders"])
        S = range(d["n_stations"])
        T = range(d["n_periods"])
        self.sets = {"I": I, "S": S, "T": T}

        self.x = {}
        self.c = {}

        for t in T:
            for s in S:
                for i in I:
                    self.x[t, s, i] = 0

        for t in T:
            for i in I:
                self.c[i, t] = 0

    def _calculate_inventory(self, t, s, i):
        d = self.data
        current_level = 0
        if t == 0:
            return current_level
        else:
            for _t in range(t):
                current_level += self.x[_t, s, i] / d["R"][(i, s)]
                if s < len(d["machine_groups"]) - 1:
                    current_level -= self.x[_t, s + 1, i] / d["R"][(i, s + 1)]
                else:
                    current_level -= self.c[i, _t] * 1.0
        return current_level

    def solve_model(self):
        d = self.data
        I = self.sets["I"]
        S = self.sets["S"]
        T = self.sets["T"]

        # Sort orders by deadline
        orders = sorted([(i, d["D"][i]) for i in I], key=lambda x: x[1])

        for i, deadline in orders:
            if not self._schedule_order(i, deadline):
                return None

        return None

    def _schedule_order(self, order_i, deadline):
        d = self.data
        T = self.sets["T"]
        S = self.sets["S"]
        P = range(d["n_products"])

        # Try to schedule as late as possible but before deadline
        for t in range(min(deadline // d["minute_per_period"], d["n_periods"]))[::-1]:
            # Check if we can produce and deliver in this period
            can_produce = True

            # Calculate required production at each station
            required_prod = {}
            required_space = {}
            for s in reversed(S):  # Start from last station
                if d["R"][(order_i, s)] > 1e-6:
                    required_prod[s] = d["R"][(order_i, s)]
                    for g in range(len(d["machine_groups"])):
                        required_space[g] = d["K"][(order_i, g)]
                else:
                    required_prod[s] = 0

            # Calculate required space
            

            for g in range(len(d["machine_groups"])):


    def verify_solution(self, debug=False):
        try:
            self._verify_solution()
            return True
        except AssertionError as e:
            if debug:
                raise e
            return False

    def _verify_solution(self):
        d = self.data
        I = self.sets["I"]
        S = self.sets["S"]
        T = self.sets["T"]

        self.y = {}
        self.h_prev = {}
        self.h_next = {}
        self.y = {}
        self.c = {}
        self.p = {}
        self.q = {}

        for t in T:
            for s in S:
                for i in I:
                    self.h_prev[t, s, i] = 0
                    self.h_next[t, s, i] = 0
                    self.y[t, s, i] = 0
        for i in I:
            for t in T:
                self.c[i, t] = 0
            self.p[i] = 0
            self.q[i] = 0

        # Constraints:
        # (a) Initial inventory level is 0
        for s in S:
            for i in I:
                self.h_prev[0, s, i] = 0

        # (1) Inventory flow at stations (except last station)
        for t in T:
            for s in S[:-1]:
                for i in I:
                    self.h_next[t, s, i] = (
                        self.h_prev[t, s, i]
                        + (self.x[t, s, i] / d["R"][(i, s)])
                        - (self.x[t, s + 1, i] / d["R"][(i, s + 1)])
                    )

        # (2) Inventory flow at the last station
        for t in T:
            for i in I:
                self.h_next[t, S[-1], i] = (
                    self.h_prev[t, S[-1], i]
                    + (self.x[t, S[-1], i] / d["R"][(i, S[-1])])
                    - 1.0 * self.c[i, t]
                )

        # (c) inventory level must between 0 and 1
        for t in T:
            for s in S:
                for i in I:
                    assert self.h_prev[t, s, i] >= 1e-6
                    assert self.h_prev[t, s, i] - 1 <= 1e-6

        # (3) Each order must be delivered in exactly one period.
        for i in I:
            assert sum(self.c[i, t] for t in T) == 1

        # (4) Linking production to binary indicator.

        for t in T:
            for s in S:
                for i in I:
                    if self.x[t, s, i] >= 1e-6:
                        self.y[t, s, i] = 1

        # (5) Time limit for each station
        for t in T:
            for s in S:
                assert (
                    sum(self.x[t, s, i] for i in I)
                    + sum(self.y[t, s, i] * d["A"][(i, s)] for i in I)
                    - d["minute_per_period"]
                    <= 1e-6
                )

        # (6) Delivery earlyness and lateness calculation

        for i in I:
            delivery_time = (sum(t * self.c[i, t] for t in T)) * d["minute_per_period"]
            if delivery_time >= d["D"][i]:
                self.p[i] = abs(delivery_time - d["D"][i])
                self.q[i] = 0
            else:
                self.p[i] = 0
                self.q[i] = abs(delivery_time - d["D"][i])

        # (8) Inventory flow between periods
        for t in T[:-1]:
            for s in S:
                for i in I:
                    assert (self.h_prev[t + 1, s, i] - self.h_next[t, s, i]) <= 1e-6

        # (9) Delivery constraint, can't deliver before the order is completed
        for t in T:
            for s in S[:-1]:
                for i in I:
                    if d["delta"][s] == 1:
                        assert (
                            self.h_prev[t, s, i]
                            - self.x[t, s + 1, i] / d["R"][(i, s + 1)]
                            >= 1e-6
                        )

        # (10) Storage limit

        for t in T:
            for g in range(len(d["machine_groups"])):
                d["H"][g] - sum(
                    self.h_prev[t, s, i] * d["K"][(i, g)]
                    for s in d["machine_groups"][g]
                    for i in I
                ) >= 1e-6
