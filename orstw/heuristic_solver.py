from orstw.solution import Solution
from orstw.solver import NewProductionSolverV2
from orstw.models import Order, Stage, TimeSlot, HeuristicOrder, HeuristicOrderStage

import math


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
        self.alpha = data["alpha"]
        self.beta = data["beta"]
        self.stages_cnt = data["n_stations"]
        self.period_cnt = data["n_periods"]
        self.orders_cnt = data["n_orders"]
        self.stage_capacity = data["minute_per_period"]  # Capacity per day per stage
        self.stages = self.add_stages(
            self.stages_cnt, self.period_cnt, self.stage_capacity
        )
        self.orders = self.add_orders(self.orders_cnt, self.stages_cnt)

        self.solution = []
        self.total_early_panalty = 0
        self.total_late_panalty = 0

    def add_stages(self, stages_cnt, period_cnt, stage_capacity):
        stages = []
        for s in range(stages_cnt):
            stages.append(Stage(stage_capacity, period_cnt))
        return stages

    def add_orders(self, orders_cnt, stages_cnt):
        orders = []
        R = self.data["R"]
        A = self.data["A"]
        for i in range(orders_cnt):
            Q = self.data["Q_penalty"][i]
            P = self.data["P_penalty"][i]
            D = self.data["D"][i]
            adjusted_R = [R[i, s] + A[i, s] for s in range(stages_cnt)]
            orders.append(Order(id=i, Q=Q, P=P, D=D, R=adjusted_R))
        return orders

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
                self.c[(i, t)] = 0

    def solve_model(self):
        self.orders = sorted(self.orders, key=lambda x: x.D)
        for order in self.orders:
            self.schedule_order_backward(order)
        # print(f"Total early delivery time: {self.total_early_panalty}")
        # print(f"Total late delivery time: {self.total_late_panalty}")
        # print(f"Sum: {self.total_early_panalty + self.total_late_panalty}")
        for scheduled_order in self.solution:
            # print(
            #    f"Order id: {scheduled_order.order_id}, due time = {scheduled_order.deadline}"
            # )
            for stage in scheduled_order.stages:
                # print(f"Stage id: {stage.stage_id}")
                if stage.process_periods is not None:
                    for period in stage.process_periods:
                        # print(period.start_time, period.end_time)
                        mip_period = int(
                            period.start_time / self.data["minute_per_period"]
                        )
                        self.x[mip_period, stage.stage_id, scheduled_order.order_id] = (
                            period.end_time - period.start_time
                        )
        print("x:")
        print(self.x)
        print("c:")
        print(self.c)

    def schedule_order_backward(self, order: Order):
        order_stage_times = [None for _ in range(self.stages_cnt)]
        next_stage_start_time = order.D
        min_start_time_limit = 0

        # First, try backward scheduling
        for stage_id in reversed(range(self.stages_cnt)):
            stage = self.stages[stage_id]
            processing_time = order.R[stage_id]
            # Keep looking further back to find a slot
            if abs(processing_time - 10e-6) < 0.01:
                order_stage_times[stage_id] = (stage, None)
            else:
                available_slot = stage.find_available_slot_backward(
                    processing_time=processing_time,
                    latest_end_time=next_stage_start_time,
                    earliest_start_time=min_start_time_limit,
                )
                if available_slot is None:
                    # Backward scheduling failed, proceed to forward scheduling
                    # print(f"Backward scheduling failed for order {order.id} at stage {stage_id}.")
                    self.schedule_order_forward(order)
                    return  # Exit the backward scheduling function
                else:
                    # print(f"Order {order.id} scheduled at stage {stage_id} (backward).")
                    # Schedule the job in the stage
                    order_stage_times[stage_id] = (stage, available_slot)
                next_stage_start_time = available_slot[0][0]

        # If backward scheduling was successful, schedule the jobs
        for stage_id, (stage, slots) in enumerate(order_stage_times):
            if slots is not None:
                stage.schedule_job(slots)
                heuristic_slots = [
                    TimeSlot(start_time=x[0], end_time=x[1]) for x in slots
                ]
            else:
                heuristic_slots = None
            order_stage_times[stage_id] = HeuristicOrderStage(
                stage_id=stage_id, process_periods=heuristic_slots
            )

        final_completion_time = order_stage_times[-1].process_periods[-1].end_time
        self.c[
            (order.id, int(final_completion_time / self.data["minute_per_period"]))
        ] = 1
        early_panalty = (
            int(max(0, order.D - final_completion_time) / self.stage_capacity) * order.Q
        )
        late_panalty = (
            int(
                max(0, final_completion_time + self.stage_capacity - order.D)
                / self.stage_capacity
            )
            * order.P
        )
        self.total_early_panalty += early_panalty
        self.total_late_panalty += late_panalty
        # Add the order to the solution
        self.solution.append(
            HeuristicOrder(
                order_id=order.id,
                deadline=order.D,
                stages=order_stage_times,
                earlyPanalty=early_panalty * self.alpha,
                latePanalty=late_panalty * self.beta,
            )
        )

    def schedule_order_forward(self, order: Order):
        # print(f"Forward scheduling for order {order.id}.")
        # Forward scheduling starting from the earliest possible time
        order_stage_times = []
        prev_stage_end_time = 0  # Start from the earliest time

        for stage_id in range(self.stages_cnt):
            stage = self.stages[stage_id]
            processing_time = order.R[stage_id]
            # print(f"Scheduling stage {stage_id} with processing time {processing_time}.")
            # Find the earliest slot starting after the previous stage's end time
            if abs(processing_time - 10e-6) < 0.01:
                order_stage_times.append(
                    HeuristicOrderStage(stage_id=stage_id, process_periods=None)
                )
            else:
                available_slot = stage.find_available_slot_forward(
                    processing_time=processing_time,
                    earliest_start_time=prev_stage_end_time,
                )
                if available_slot is None:
                    # Cannot schedule the order
                    print(
                        f"Cannot schedule order {order.id} at stage {stage_id} in forward scheduling"
                    )
                    return  # Exit the function
                else:
                    # print(f"Order {order.id} scheduled at stage {stage_id} (forward).")
                    # Schedule the job in the stage
                    stage.schedule_job(available_slot)
                    # Record the start and end times
                    heuristic_slots = [
                        TimeSlot(start_time=x[0], end_time=x[1]) for x in available_slot
                    ]
                    order_stage_times.append(
                        HeuristicOrderStage(
                            stage_id=stage_id, process_periods=heuristic_slots
                        )
                    )
                    # Update the earliest start time for the next stage
                    prev_stage_end_time = available_slot[-1][1]

        # Calculate early or late delivery times
        final_completion_time = order_stage_times[-1].process_periods[-1].end_time
        self.c[
            (order.id, int(final_completion_time / self.data["minute_per_period"]))
        ] = 1
        early_panalty = (
            int(max(0, order.D - final_completion_time) / self.stage_capacity) * order.Q
        )
        late_panalty = (
            int(
                max(0, final_completion_time + self.stage_capacity - order.D)
                / self.stage_capacity
            )
            * order.P
        )
        self.total_early_panalty += early_panalty
        self.total_late_panalty += late_panalty
        # Add the order to the solution
        self.solution.append(
            HeuristicOrder(
                order_id=order.id,
                deadline=order.D,
                stages=order_stage_times,
                earlyPanalty=early_panalty * self.alpha,
                latePanalty=late_panalty * self.beta,
            )
        )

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
        self.p = {}
        self.q = {}

        for t in T:
            for s in S:
                for i in I:
                    self.h_prev[t, s, i] = 0
                    self.h_next[t, s, i] = 0
                    self.y[t, s, i] = 0
        for i in I:
            self.p[i] = 0
            self.q[i] = 0

        # Constraints:
        # (a) Initial inventory level is 0
        for s in S:
            for i in I:
                self.h_prev[0, s, i] = 0
                self.h_next[0, s, i] = 0

        # (1) Inventory flow at stations (except last station)
        for t in T:
            for s in S[:-1]:
                for i in I:
                    if t != 0:
                        self.h_prev[t, s, i] = self.h_next[t - 1, s, i]
                    self.h_next[t, s, i] = (
                        self.h_prev[t, s, i]
                        + (self.x[t, s, i] / d["R"][(i, s)])
                        - (self.x[t, s + 1, i] / d["R"][(i, s + 1)])
                    )

        # (2) Inventory flow at the last station
        for t in T:
            for i in I:
                if t != 0:
                    self.h_prev[t, s, i] = self.h_next[t - 1, s, i]
                self.h_next[t, S[-1], i] = (
                    self.h_prev[t, S[-1], i]
                    + (self.x[t, S[-1], i] / d["R"][(i, S[-1])])
                    - 1.0 * self.c[(i, t)]
                )

        # (c) inventory level must between 0 and 1
        for t in T:
            for s in S:
                for i in I:
                    assert self.h_prev[t, s, i] >= 1e-6 or self.h_prev[t, s, i] == 0
                    print((t, s, i), self.h_prev[t, s, i])
                    assert self.h_prev[t, s, i] - 1 <= 1e-6

        # (3) Each order must be delivered in exactly one period.
        for i in I:
            assert sum(self.c[(i, t)] for t in T) == 1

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
            delivery_time = (sum(t * self.c[(i, t)] for t in T)) * d[
                "minute_per_period"
            ]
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
                    assert (
                        abs(self.h_prev[t + 1, s, i] - self.h_next[t, s, i])
                    ) <= 1e-6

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


class NewHeuristicSolverV2(NewHeuristicSolverV1):
    def __init__(self, data):
        super().__init__(data)

    def solve_model(self):
        # get in what order the orders should be processed
        # sorted by self.data["D"]
        # e.g. self.data["D"] = [1, 3, 2] -> process_sequence = [0, 2, 1]
        process_sequence = sorted(
            range(len(self.data["D"])), key=lambda x: self.data["D"][x]
        )

        for order_id in process_sequence:
            scheduled = False
            for t in range(self.data["D"][order_id] + 1, self.period_cnt):
                scheduling_result = self._schedule_backword(order_id, t)
                if scheduling_result is not None:
                    self._apply_scheduling_result(order_id, scheduling_result)
                    scheduled = True
                    break

            if not scheduled:
                raise Exception(f"Order {order_id} cannot be scheduled")

    def _schedule_backword(self, order_id, time):
        pass

    def _check_residual(self, stage_id, time):
        time_constraint = self.d["minute_per_period"]
        machine_group_index = -1
        for i in range(len(self.data["machine_groups"])):
            if stage_id in self.data["machine_groups"][i]:
                machine_group_index = i
                break
        assert machine_group_index != -1
        space_constraint = self.data["H"][machine_group_index]

        # calculate the residual time

        residule_time = time_constraint

        for i in range(self.data["n_orders"]):
            if (
                self.x[time, stage_id, i] > 1e-4
                and self.data["R"][(i, stage_id)] > 1e-4
            ):
                residule_time -= self.x[time, stage_id, i]
                residule_time -= self.data["A"][(i, stage_id)]

            assert residule_time >= 0
            # calculate the residual space
        residual_space = space_constraint

        for i in range(self.data["n_orders"]):
            for t in range(time):
                for s in range(self.data["machine_groups"][machine_group_index]):
                    if self.x[t, s, i] > 1e-4 and self.data["R"][(i, s)] > 1e-4:
                        residual_space -= self.data["K"][(i, s)] * (
                            self.x[t, s, i] / self.data["R"][(i, s)]
                        )
                        if machine_group_index != 0:
                            pass
                        # TODO: implement this

