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

    def solve_model(self):
        return self.solver
