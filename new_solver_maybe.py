from ortools.linear_solver import pywraplp
import numpy as np
from collections import defaultdict


class ProductionModel:
    def __init__(self, num_orders, num_time_periods, num_stages, num_jobs):
        # Initialize parameters
        self.num_orders = num_orders
        self.num_time_periods = num_time_periods
        self.num_stages = num_stages
        self.num_jobs = num_jobs
        self.solver = None
        self.variables = {}

    def generate_test_data(self):
        # Generate random test data
        np.random.seed(0)
        self.L = np.random.randint(50, 100, size=self.num_stages)
        self.K = np.random.randint(1, 10, size=(self.num_stages, self.num_jobs))
        self.D = np.random.randint(5, 10, size=self.num_orders)
        self.R = np.random.randint(10, 20, size=(self.num_orders, self.num_jobs))
        self.P = np.random.randint(1, 5, size=self.num_orders)
        self.Q = np.random.randint(5, 10, size=self.num_orders)
        self.N = np.random.randint(0, 10, size=(self.num_stages, self.num_jobs))
        self.M = 10000
        self.alpha = 1
        self.beta = 1
        self.delta = [1, 1, 0, 1, 1, 1]  # If 0, can directly transfer to next stage

    def build_model(self):
        # Create solver
        self.solver = pywraplp.Solver.CreateSolver("SCIP")
        if not self.solver:
            print("Solver not created.")
            return False

        # Define decision variables
        x = {}
        h_prev = {}
        h_next = {}
        y = {}
        c = {}
        z = {}
        w = {}
        for t in range(self.num_time_periods):
            for s in range(self.num_stages):
                for j in range(self.num_jobs):
                    x[t, s, j] = self.solver.NumVar(
                        0, self.solver.infinity(), f"x_{t}_{s}_{j}"
                    )
                    h_prev[t, s, j] = self.solver.NumVar(
                        0, self.solver.infinity(), f"h_prev_{t}_{s}_{j}"
                    )
                    h_next[t, s, j] = self.solver.NumVar(
                        0, self.solver.infinity(), f"h_next_{t}_{s}_{j}"
                    )
                    y[t, s, j] = self.solver.BoolVar(f"y_{t}_{s}_{j}")
        for i in range(self.num_orders):
            for t in range(self.num_time_periods):
                c[i, t] = self.solver.BoolVar(f"c_{i}_{t}")
            z[i] = self.solver.NumVar(0, self.solver.infinity(), f"z_{i}")
            w[i] = self.solver.NumVar(0, self.solver.infinity(), f"w_{i}")

        # Store variables for later use
        self.variables = {
            "x": x,
            "h_prev": h_prev,
            "h_next": h_next,
            "y": y,
            "c": c,
            "z": z,
            "w": w,
        }

        # Add constraints
        # 1. Inventory balance (non-final stages)
        for t in range(self.num_time_periods):
            for s in range(self.num_stages - 1):
                for j in range(self.num_jobs):
                    self.solver.Add(
                        h_next[t, s, j] == h_prev[t, s, j] + x[t, s, j] - x[t, s + 1, j]
                    )

        # 2. Inventory balance (final stage)
        for t in range(self.num_time_periods):
            for j in range(self.num_jobs):
                delivery = sum(self.R[i, j] * c[i, t] for i in range(self.num_orders))
                self.solver.Add(
                    h_next[t, self.num_stages - 1, j]
                    == h_prev[t, self.num_stages - 1, j]
                    + x[t, self.num_stages - 1, j]
                    - delivery
                )

        # 3. Each order delivered once
        for i in range(self.num_orders):
            self.solver.Add(sum(c[i, t] for t in range(self.num_time_periods)) == 1)

        # 4. Processing indicator
        for t in range(self.num_time_periods):
            for s in range(self.num_stages):
                for j in range(self.num_jobs):
                    self.solver.Add(x[t, s, j] <= self.M * y[t, s, j])

        # 5. Capacity constraint
        for t in range(self.num_time_periods):
            for s in range(self.num_stages):
                self.solver.Add(
                    sum(self.K[s, j] * x[t, s, j] for j in range(self.num_jobs))
                    <= self.L[s]
                )

        # 6. Early delivery calculation
        for i in range(self.num_orders):
            delivery_time = sum(t * c[i, t] for t in range(self.num_time_periods))
            self.solver.Add(z[i] >= self.D[i] - delivery_time)

        # 7. Late delivery calculation
        for i in range(self.num_orders):
            delivery_time = sum(t * c[i, t] for t in range(self.num_time_periods))
            self.solver.Add(w[i] >= delivery_time - self.D[i])

        # 8. Initial inventory
        for s in range(self.num_stages):
            for j in range(self.num_jobs):
                self.solver.Add(h_prev[0, s, j] == self.N[s, j])

        # 9. Delivery constraint
        for t in range(self.num_time_periods):
            for s in range(self.num_stages - 1):
                if self.delta[s] == 1:
                    for j in range(self.num_jobs):
                        self.solver.Add(x[t, s + 1, j] <= h_prev[t, s, j])

        # 10. Inventory continuity
        for t in range(self.num_time_periods - 1):
            for s in range(self.num_stages):
                for j in range(self.num_jobs):
                    self.solver.Add(h_prev[t + 1, s, j] == h_next[t, s, j])

        # Define objective function
        objective = self.alpha * sum(
            self.P[i] * z[i] for i in range(self.num_orders)
        ) + self.beta * sum(self.Q[i] * w[i] for i in range(self.num_orders))
        self.solver.Minimize(objective)
        return True

    def solve(self):
        # Solve the model
        status = self.solver.Solve()
        return status

    def trace_order_journey(self, order_id):
        """Trace the journey of an order through each workstation until delivery"""
        if not hasattr(self, "variables"):
            print("Model not solved yet")
            return

        x = self.variables["x"]
        c = self.variables["c"]

        # Find delivery time
        delivery_time = None
        for t in range(self.num_time_periods):
            if c[order_id, t].solution_value() > 0.5:
                delivery_time = t
                break

        if delivery_time is None:
            print(f"Order {order_id} has no delivery time in the solution")
            return

        print(f"\n===== Order {order_id} Journey =====")
        print(f"Delivery Time: {delivery_time}")

        # Identify which products are part of this order
        order_products = {}
        for j in range(self.num_jobs):
            if self.R[order_id, j] > 0:
                order_products[j] = self.R[order_id, j]

        print(f"Order requires products: {order_products}")

        # Track production at each stage that may contribute to this order
        # We'll work backwards from the delivery time
        stage_activity = defaultdict(list)

        # Check the last stage first (where the order is delivered)
        last_stage = self.num_stages - 1

        # Look at production in each time period and stage
        for s in range(self.num_stages):
            for t in range(self.num_time_periods):
                for j in order_products:
                    if (
                        x[t, s, j].solution_value() > 0.01
                    ):  # Some significant production
                        # Store as (time, product, quantity)
                        stage_activity[s].append((t, j, x[t, s, j].solution_value()))

        # Display production activities by stage that contribute to the order
        for s in range(self.num_stages):
            if stage_activity[s]:
                print(f"\nStage {s} activities:")
                for t, j, qty in sorted(stage_activity[s]):
                    print(f"  Time {t}: Produced {qty:.2f} units of product {j}")

        # Calculate when the order would be ready at each stage
        # This is an approximation since the model doesn't explicitly track orders
        print("\nEstimated order progress:")
        stage_ready_time = {}

        # For the last stage, it's ready at delivery time
        stage_ready_time[last_stage] = delivery_time

        # Work backwards through the stages
        for s in range(last_stage - 1, -1, -1):
            # Find the latest production time before the next stage is ready
            next_stage = s + 1
            next_ready_time = stage_ready_time.get(next_stage, delivery_time)

            # Find production activities at this stage that could feed the next stage
            relevant_activities = [
                (t, j, qty) for t, j, qty in stage_activity[s] if t < next_ready_time
            ]

            if relevant_activities:
                # Take the latest production time as when this stage completes
                latest_time = max(t for t, _, _ in relevant_activities)
                stage_ready_time[s] = latest_time
            else:
                # If no relevant activities, estimate based on the next stage
                stage_ready_time[s] = max(0, next_ready_time - 1)

        # Print the estimated timeline
        print("\nEstimated order timeline:")
        for s in range(self.num_stages):
            ready_time = stage_ready_time.get(s, "unknown")
            print(f"  Stage {s}: Ready at time {ready_time}")
        print(f"  Delivered at time {delivery_time}")


def main():
    # Model parameters
    num_orders = 3
    num_time_periods = num_orders * 10
    num_stages = 6
    num_jobs = 5

    # Create and solve model
    model = ProductionModel(num_orders, num_time_periods, num_stages, num_jobs)
    model.generate_test_data()

    if model.build_model():
        status = model.solve()

        # Process results
        if status == pywraplp.Solver.OPTIMAL:
            print("Solution found:")
            print(f"Objective value: {model.solver.Objective().Value()}")

            # Show delivery times
            for i in range(model.num_orders):
                for t in range(model.num_time_periods):
                    if model.variables["c"][i, t].solution_value() > 0.5:
                        print(f"Order {i} delivered at time {t}")

            # Trace journey for each order
            for order_id in range(model.num_orders):
                model.trace_order_journey(order_id)
        else:
            print("No solution found.")


if __name__ == "__main__":
    main()
