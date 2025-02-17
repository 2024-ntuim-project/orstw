from ortools.linear_solver import pywraplp


def main():
    # Create the solver using CBC (or another available MIP solver)
    solver = pywraplp.Solver.CreateSolver("CBC")
    if not solver:
        print("Solver not found.")
        return

    # -------------------------------
    # 1. SETS AND SAMPLE DATA
    # -------------------------------
    # For demonstration, we use small index sets.
    n_orders = 2  # Number of manufacturing orders (I)
    n_periods = 5  # Number of time periods (T), e.g., days 0,...,4
    n_stations = 3  # Number of production stages/workstations (S)
    n_products = 2  # Number of products (P)

    I = range(n_orders)
    T = range(n_periods)
    S = range(n_stations)
    P = range(n_products)

    # Sample parameter values (in practice, use your real data)
    # Production conversion rates: W[s, p]
    W = {(s, p): 1.0 for s in S for p in P}
    # Unit capacity consumption: K[s, p]
    K = {(s, p): 1.0 for s in S for p in P}
    # Capacity limit at each workstation: L[s]
    L = {s: 100.0 for s in S}
    # Order deadlines (assume deadline is a time period index)
    D = {i: 3 for i in I}  # e.g. all orders due by period 3
    # Order demand: R[i, p]
    R = {(i, p): 10.0 for i in I for p in P}
    # Inventory (work-in-progress) capacity at each station: H[s]
    H = {s: 50.0 for s in S}
    # Early and late penalties for each order: P_penalty[i] and Q_penalty[i]
    P_penalty = {i: 10.0 for i in I}
    Q_penalty = {i: 20.0 for i in I}
    # Startup cost per station: A[s]
    A = {s: 5.0 for s in S}
    # Initial inventory: N[s, p] at time 0
    N = {(s, p): 0.0 for s in S for p in P}

    # Big-M value and weight parameters for the objective
    M_val = 1000.0
    alpha = 1.0
    beta = 1.0

    # -------------------------------
    # 2. DECISION VARIABLES
    # -------------------------------
    # x[t,s,p]: production input at time t, station s for product p (continuous >= 0)
    x = {}
    for t in T:
        for s in S:
            for p in P:
                x[t, s, p] = solver.NumVar(0, solver.infinity(), f"x_{t}_{s}_{p}")

    # h_prev[t,s,p]: inventory at the beginning of period t at station s for product p
    h_prev = {}
    for t in T:
        for s in S:
            for p in P:
                h_prev[t, s, p] = solver.NumVar(
                    0, solver.infinity(), f"hprev_{t}_{s}_{p}"
                )

    # h_next[t,s,p]: inventory at the end of period t at station s for product p
    h_next = {}
    for t in T:
        for s in S:
            for p in P:
                h_next[t, s, p] = solver.NumVar(
                    0, solver.infinity(), f"hnext_{t}_{s}_{p}"
                )

    # y[t,s,p]: binary indicator if station s produces product p in period t
    y = {}
    for t in T:
        for s in S:
            for p in P:
                y[t, s, p] = solver.IntVar(0, 1, f"y_{t}_{s}_{p}")

    # c[i,t]: binary variable indicating if order i is delivered in period t
    c = {}
    for i in I:
        for t in T:
            c[i, t] = solver.IntVar(0, 1, f"c_{i}_{t}")

    # z[i]: time units order i is delivered early (auxiliary)
    z = {}
    for i in I:
        z[i] = solver.NumVar(0, solver.infinity(), f"z_{i}")

    # w[i]: time units order i is delivered late (auxiliary)
    w = {}
    for i in I:
        w[i] = solver.NumVar(0, solver.infinity(), f"w_{i}")

    # -------------------------------
    # 3. CONSTRAINTS
    # -------------------------------
    # (1) For each period t, station s (except last), product p:
    #     h_next[t,s,p] = h_prev[t,s,p] + W[s,p] * x[t,s,p] - x[t,s+1,p]
    for t in T:
        for s in S:
            if s < n_stations - 1:
                for p in P:
                    solver.Add(
                        h_next[t, s, p]
                        == h_prev[t, s, p] + W[s, p] * x[t, s, p] - x[t, s + 1, p]
                    )

    # (2) For the last station s = n_stations - 1:
    #     h_next[t,last,s,p] = h_prev[t,last,s,p] + W[last,p]*x[t,last,p] - sum_i R[i,p]*c[i,t]
    last_s = n_stations - 1
    for t in T:
        for p in P:
            solver.Add(
                h_next[t, last_s, p]
                == h_prev[t, last_s, p]
                + W[last_s, p] * x[t, last_s, p]
                - sum(R[i, p] * c[i, t] for i in I)
            )

    # (3) Each order must be delivered in exactly one period
    for i in I:
        solver.Add(sum(c[i, t] for t in T) == 1)

    # (4) Linking production and binary indicator: x[t,s,p] <= M * y[t,s,p]
    for t in T:
        for s in S:
            for p in P:
                solver.Add(x[t, s, p] <= M_val * y[t, s, p])

    # (5) Capacity limit at each station and period:
    #     sum_{p in P} (K[s,p] * x[t,s,p] + A[s] * y[t,s,p]) <= L[s]
    for t in T:
        for s in S:
            solver.Add(
                sum(K[s, p] * x[t, s, p] for p in P) + sum(A[s] * y[t, s, p] for p in P)
                <= L[s]
            )

    # (6) Inventory storage limit at each station and period:
    #     Here we limit the beginning-of-period inventory.
    for t in T:
        for s in S:
            solver.Add(sum(h_prev[t, s, p] for p in P) <= H[s])

    # (7) Early delivery penalty: z[i] >= D[i] - sum_{t in T} (t * c[i,t])
    for i in I:
        solver.Add(z[i] >= D[i] - sum(t * c[i, t] for t in T))

    # (8) Late delivery penalty: w[i] >= sum_{t in T} (t * c[i,t]) - D[i]
    for i in I:
        solver.Add(w[i] >= sum(t * c[i, t] for t in T) - D[i])

    # (9) Initial inventory: at time 0, h_prev[0,s,p] = N[s,p]
    t0 = 0
    for s in S:
        for p in P:
            solver.Add(h_prev[t0, s, p] == N[s, p])

    # (10) Production cannot exceed available inventory from previous stage:
    #       For s >= 1, x[t,s,p] <= h_prev[t, s-1, p]
    for t in T:
        for s in S:
            if s >= 1:
                for p in P:
                    solver.Add(x[t, s, p] <= h_prev[t, s - 1, p])

    # (11) Inventory flow between periods:
    #       For all t < last period, h_prev[t+1,s,p] = h_next[t,s,p]
    for t in T:
        if t < n_periods - 1:
            for s in S:
                for p in P:
                    solver.Add(h_prev[t + 1, s, p] == h_next[t, s, p])

    # (12) Nonnegativity and binary definitions are already handled by variable domains.

    # -------------------------------
    # 4. OBJECTIVE FUNCTION
    # -------------------------------
    # Objective: minimize sum_{t in T} (t * c[0,t]) + α * sum_{i in I} P_penalty[i]*z[i] + β * sum_{i in I} Q_penalty[i]*w[i]
    # Here we assume that order 0 is the “latest” order whose delivery time we wish to minimize.
    objective = solver.Objective()
    for t in T:
        objective.SetCoefficient(c[0, t], t)
    for i in I:
        objective.SetCoefficient(z[i], alpha * P_penalty[i])
        objective.SetCoefficient(w[i], beta * Q_penalty[i])
    objective.SetMinimization()

    # -------------------------------
    # 5. SOLVE THE MODEL
    # -------------------------------
    status = solver.Solve()
    if status == pywraplp.Solver.OPTIMAL:
        print("Optimal objective value =", solver.Objective().Value())
        # (Optionally) print selected variable values
        for t in T:
            for s in S:
                for p in P:
                    if x[t, s, p].solution_value() > 1e-6:
                        print(f"x[{t},{s},{p}] = {x[t, s, p].solution_value()}")
        for i in I:
            delivery_period = [t for t in T if c[i, t].solution_value() > 0.5]
            print(f"Order {i} delivered in period: {delivery_period}")
    else:
        print("The solver could not find an optimal solution.")


if __name__ == "__main__":
    main()
