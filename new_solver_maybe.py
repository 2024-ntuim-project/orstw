from ortools.linear_solver import pywraplp
import numpy as np

# 生成測試資料
np.random.seed(0)
num_orders = 3
num_time_periods = num_orders * 10
num_stages = 6
num_jobs = 5
L = np.random.randint(50, 100, size=num_stages)
K = np.random.randint(1, 10, size=(num_stages, num_jobs))
D = np.random.randint(5, 10, size=num_orders)
R = np.random.randint(10, 20, size=(num_orders, num_jobs))
P = np.random.randint(1, 5, size=num_orders)
Q = np.random.randint(5, 10, size=num_orders)
N = np.random.randint(0, 10, size=(num_stages, num_jobs))
M = 10000
alpha = 1
beta = 1
delta = [1, 1, 0, 1, 1, 1]

# 創建求解器
solver = pywraplp.Solver.CreateSolver("SCIP")
if not solver:
    print("Solver not created.")
    exit()

# 定義決策變數
x = {}
h_prev = {}
h_next = {}
y = {}
c = {}
z = {}
w = {}
for t in range(num_time_periods):
    for s in range(num_stages):
        for j in range(num_jobs):
            x[t, s, j] = solver.NumVar(0, solver.infinity(), f"x_{t}_{s}_{j}")
            h_prev[t, s, j] = solver.NumVar(0, solver.infinity(), f"h_prev_{t}_{s}_{j}")
            h_next[t, s, j] = solver.NumVar(0, solver.infinity(), f"h_next_{t}_{s}_{j}")
            y[t, s, j] = solver.BoolVar(f"y_{t}_{s}_{j}")
for i in range(num_orders):
    for t in range(num_time_periods):
        c[i, t] = solver.BoolVar(f"c_{i}_{t}")
    z[i] = solver.NumVar(0, solver.infinity(), f"z_{i}")
    w[i] = solver.NumVar(0, solver.infinity(), f"w_{i}")

# 添加限制式
# 1. 庫存平衡（非最終階段）
for t in range(num_time_periods):
    for s in range(num_stages - 1):
        for j in range(num_jobs):
            solver.Add(h_next[t, s, j] == h_prev[t, s, j] + x[t, s, j] - x[t, s + 1, j])

# 2. 庫存平衡（最終階段）
for t in range(num_time_periods):
    for j in range(num_jobs):
        delivery = sum(R[i, j] * c[i, t] for i in range(num_orders))
        solver.Add(
            h_next[t, num_stages - 1, j]
            == h_prev[t, num_stages - 1, j] + x[t, num_stages - 1, j] - delivery
        )

# 3. 每單交貨一次
for i in range(num_orders):
    solver.Add(sum(c[i, t] for t in range(num_time_periods)) == 1)

# 4. 處理指示
for t in range(num_time_periods):
    for s in range(num_stages):
        for j in range(num_jobs):
            solver.Add(x[t, s, j] <= M * y[t, s, j])

# 5. 產能限制
for t in range(num_time_periods):
    for s in range(num_stages):
        solver.Add(sum(K[s, j] * x[t, s, j] for j in range(num_jobs)) <= L[s])

# 6. 提早交貨計算
for i in range(num_orders):
    delivery_time = sum(t * c[i, t] for t in range(num_time_periods))
    solver.Add(z[i] >= D[i] - delivery_time)

# 7. 延遲交貨計算
for i in range(num_orders):
    delivery_time = sum(t * c[i, t] for t in range(num_time_periods))
    solver.Add(w[i] >= delivery_time - D[i])

# 8. 初始庫存
for s in range(num_stages):
    for j in range(num_jobs):
        solver.Add(h_prev[0, s, j] == N[s, j])

# 9. 交貨限制
for t in range(num_time_periods):
    for s in range(num_stages - 1):
        if delta[s] == 1:
            for j in range(num_jobs):
                solver.Add(x[t, s + 1, j] <= h_prev[t, s, j])

# 10. 庫存連續性
for t in range(num_time_periods - 1):
    for s in range(num_stages):
        for j in range(num_jobs):
            solver.Add(h_prev[t + 1, s, j] == h_next[t, s, j])

# 定義目標函數
objective = (
    sum(t * c[0, t] for t in range(num_time_periods))
    + alpha * sum(P[i] * z[i] for i in range(num_orders))
    + beta * sum(Q[i] * w[i] for i in range(num_orders))
)
solver.Minimize(objective)

# 求解
status = solver.Solve()

# 輸出結果
if status == pywraplp.Solver.OPTIMAL:
    print("Solution found:")
    print(f"Objective value: {solver.Objective().Value()}")
    for i in range(num_orders):
        for t in range(num_time_periods):
            if c[i, t].solution_value() > 0.5:
                print(f"Order {i} delivered at time {t}")
else:
    print("No solution found.")
