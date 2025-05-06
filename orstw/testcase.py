import random
import os
import pickle
import time
import pandas as pd


# testcase.py
class TestCase:
    @staticmethod
    def get_sample_data(case_id=0):
        """Get sample data for different test cases.

        Args:
            case_id (int): Test case identifier
                0: Small test case (default)
                1: Medium-sized test case
                2: Large test case
        """
        if case_id == 0:
            # Small test case (original)
            return TestCase._get_small_case()
        elif case_id == 1:
            return TestCase._get_medium_case()
        elif case_id == 2:
            return TestCase._get_large_case()
        else:
            raise ValueError(f"Unknown case_id: {case_id}")

    @staticmethod
    def _get_small_case():
        n_orders = 2
        n_periods = 20
        n_stations = 3
        n_products = 2
        I = range(n_orders)
        return {
            "n_orders": n_orders,
            "n_periods": n_periods,
            "n_stations": n_stations,
            "n_products": n_products,
            "W": {(s, p): 1.0 for s in range(n_stations) for p in range(n_products)},
            "K": {(s, p): 1.0 for s in range(n_stations) for p in range(n_products)},
            "L": {s: 100.0 for s in range(n_stations)},
            "D": {i: 3 for i in I},
            "R": {(i, p): 10.0 for i in I for p in range(n_products)},
            "H": {s: 50.0 for s in range(n_stations)},
            "P_penalty": {i: 10.0 for i in I},
            "Q_penalty": {i: 20.0 for i in I},
            "A": {s: 5.0 for s in range(n_stations)},
            "N": {(s, p): 0.0 for s in range(n_stations) for p in range(n_products)},
            "M_val": 1000.0,
            "alpha": 1.0,
            "beta": 1.0,
        }

    @staticmethod
    def _get_medium_case():
        n_orders = 5
        n_periods = 10
        n_stations = 4
        n_products = 3
        I = range(n_orders)
        return {
            "n_orders": n_orders,
            "n_periods": n_periods,
            "n_stations": n_stations,
            "n_products": n_products,
            "W": {(s, p): 1.5 for s in range(n_stations) for p in range(n_products)},
            "K": {(s, p): 2.0 for s in range(n_stations) for p in range(n_products)},
            "L": {s: 200.0 for s in range(n_stations)},
            "D": {i: i + 4 for i in I},  # Different due dates for each order
            "R": {(i, p): 15.0 for i in I for p in range(n_products)},
            "H": {s: 75.0 for s in range(n_stations)},
            "P_penalty": {i: 15.0 for i in I},
            "Q_penalty": {i: 25.0 for i in I},
            "A": {s: 8.0 for s in range(n_stations)},
            "N": {(s, p): 10.0 for s in range(n_stations) for p in range(n_products)},
            "M_val": 2000.0,
            "alpha": 1.2,
            "beta": 1.5,
        }

    @staticmethod
    def _get_large_case():
        n_orders = 10
        n_periods = 15
        n_stations = 6
        n_products = 4
        I = range(n_orders)
        return {
            "n_orders": n_orders,
            "n_periods": n_periods,
            "n_stations": n_stations,
            "n_products": n_products,
            "W": {(s, p): 2.0 for s in range(n_stations) for p in range(n_products)},
            "K": {(s, p): 2.5 for s in range(n_stations) for p in range(n_products)},
            "L": {s: 300.0 for s in range(n_stations)},
            "D": {i: (i * 2) + 3 for i in I},  # Spread out due dates
            "R": {(i, p): 20.0 for i in I for p in range(n_products)},
            "H": {s: 100.0 for s in range(n_stations)},
            "P_penalty": {i: 20.0 for i in I},
            "Q_penalty": {i: 30.0 for i in I},
            "A": {s: 10.0 for s in range(n_stations)},
            "N": {(s, p): 20.0 for s in range(n_stations) for p in range(n_products)},
            "M_val": 3000.0,
            "alpha": 1.5,
            "beta": 2.0,
        }


class NewTestcaseV1:
    @staticmethod
    def get_sample_data(case_id=0):
        """Get sample data for different test cases.

        Args:
            case_id (int): Test case identifier
                0: Small test case (default)
                1: Medium-sized test case
                2: Large test case
        """
        if case_id == 0:
            # Small test case (original)
            return NewTestcaseV1._get_small_case()
        elif case_id == 1:
            return NewTestcaseV1._get_medium_case()
        elif case_id == 2:
            raise NotImplementedError("Large case not implemented yet.")
        else:
            raise ValueError(f"Unknown case_id: {case_id}")

    @staticmethod
    def _get_small_case():
        n_orders = 5
        n_stations = 7
        n_periods = 10
        minute_per_period = 480
        I = range(n_orders)
        S = range(n_stations)
        param = {
            "n_orders": n_orders,
            "n_stations": n_stations,
            "n_periods": n_periods,
            "minute_per_period": minute_per_period,
            "D": {
                i: random.randint(5, 10) * 480 for i in I
            },  # Different due date in minutes for each order
            "R": {
                (i, s): random.randint(60, 120) for i in I for s in S
            },  # Means how much time would it need to complete i-th order at s-th station in minutes
            "A": {
                (i, s): random.randint(10, 30) for i in I for s in S
            },  # Means the step up time in minutes for i-th order at s-th station
            "alpha": 1.0,  # Weight for early delivery penalty
            "beta": 1.0,  # Weight for late delivery penalty
            "P_penalty": {i: 15.0 for i in I},  # Penalty for early delivery
            "Q_penalty": {i: 25.0 for i in I},  # Penalty for late delivery
            "delta": [
                1,
                0,
                1,
                0,
                1,
                1,
                1,
            ],  # can directly transfer to next stage is delta[s] == 0
            "machine_groups": [[0], [1, 2], [3, 4], [5], [6]],
            "H": {
                g: random.randint(5, 10) for g in range(5)
            },  # Capacity of each machine group
            "K": {(i, s): random.randint(1, 3) for i in I for s in S},
            # Means how much space would it take to store i-th order at s-th station
            "M_val": 20000000.0,  # Big M value for binary indicator
        }

        # Technical constraints
        small_value = 1e-6
        for i in I:
            if i % 4 == 0:
                param["R"][(i, 1)] = small_value
                param["R"][(i, 3)] = small_value
                param["A"][(i, 1)] = 0
                param["A"][(i, 3)] = 0
                param["K"][(i, 1)] = 0
                param["K"][(i, 3)] = 0
            elif i % 4 == 1:
                param["R"][(i, 1)] = small_value
                param["R"][(i, 4)] = small_value
                param["A"][(i, 1)] = 0
                param["A"][(i, 4)] = 0
                param["K"][(i, 1)] = 0
                param["K"][(i, 4)] = 0
            elif i % 4 == 2:
                param["R"][(i, 2)] = small_value
                param["R"][(i, 3)] = small_value
                param["A"][(i, 2)] = 0
                param["A"][(i, 3)] = 0
                param["K"][(i, 2)] = 0
                param["K"][(i, 3)] = 0
            elif i % 4 == 3:
                param["R"][(i, 2)] = small_value
                param["R"][(i, 4)] = small_value
                param["A"][(i, 2)] = 0
                param["A"][(i, 4)] = 0
                param["K"][(i, 2)] = 0
                param["K"][(i, 4)] = 0
        return param

    @staticmethod
    def _get_medium_case():
        n_orders = 20
        n_stations = 10
        n_periods = 40
        minute_per_period = 480
        I = range(n_orders)
        S = range(n_stations)
        param = {
            "n_orders": n_orders,
            "n_stations": n_stations,
            "n_periods": n_periods,
            "minute_per_period": minute_per_period,
            "D": {
                i: random.randint(10, 40) * 480 for i in I
            },  # Different due date in minutes for each order
            "R": {
                (i, s): random.randint(60, 120) for i in I for s in S
            },  # Means how much time would it need to complete i-th order at s-th station in minutes
            "A": {
                (i, s): random.randint(30, 60) for i in I for s in S
            },  # Means the step up time in minutes for i-th order at s-th station
            "K": {
                (i, s): random.randint(1, 3) for i in I for s in S
            },  # Means how much space would it take to store i-th order at s-th station
            "alpha": random.uniform(0.5, 1.0),  # Weight for early delivery penalty
            "beta": random.uniform(0.5, 1.0),  # Weight for late delivery penalty
            "P_penalty": {
                i: random.randint(10, 20) for i in I
            },  # Penalty for early delivery
            "Q_penalty": {
                i: random.randint(10, 20) for i in I
            },  # Penalty for late delivery
            "delta": [
                1,
                0,
                0,
                1,
                0,
                1,
                0,
                0,
                1,
                1,
            ],  # can directly transfer to next stage is delta[s] == 0
            "M_val": 20000000.0,  # Big M value for binary indicator
        }

        # Technical constraints
        small_value = 1e-6
        parallel_stations = [[]]

        for idx, d in enumerate(param["delta"]):
            parallel_stations[-1].append(idx)
            if d == 1:
                parallel_stations.append([])

        if len(parallel_stations[-1]) == 0:
            parallel_stations.pop()

        for i in I:
            for stations in parallel_stations:
                activate_station = random.choices(population=stations)[0]
                for s in stations:
                    if s != activate_station:
                        param["R"][(i, s)] = small_value
                        param["A"][(i, s)] = 0
                        param["K"][(i, s)] = 0
        param["machine_groups"] = parallel_stations
        param["H"] = {g: random.randint(20, 50) for g in range(len(parallel_stations))}
        return param


class NewTestcaseV2:
    """2025-03-25 comments from lck:
    our testcases sould contain the following 9 variations, testing the 4 different constraints: 1. stations count, 2. processing time constraint 3. setup time constraint 4. space constraint
    - 1. baseline
    - 2. decrease station count
    - 3. increase station count
    - 4. decrease processing time
    - 5. increase processing time
    - 6. decrease setup time
    - 7. increase setup time
    - 8. decrease space
    - 9. increase space
    For each variation, we will run 100 testcases, with the randomized parameters.
    """

    @staticmethod
    def get_sample_data(case_id: int = 0, seq_id: int = 0, dev: bool = False):
        """Get sample data for different test cases.

        Args:
            case_id (int): Test case identifier
                0: Baseline (default)
                1: Decrease station count
                2: Increase station count
                3: Decrease processing time
                4: Increase processing time
                5: Decrease setup time
                6: Increase setup time
                7: Decrease space
                8: Increase space
        """

        save_file_path = os.path.join(
            os.path.dirname(__file__), "tmp", f"testcase_{case_id}_{seq_id}.pkl"
        )

        if os.path.exists(save_file_path):
            with open(save_file_path, "rb") as f:
                param = pickle.load(f)
            if dev:
                print(f"Loaded from {save_file_path}")
                print(param)
            return param

        if case_id == 0:
            param = NewTestcaseV2._get_baseline_case()
        elif case_id == 1:
            param = NewTestcaseV2._get_decrease_station_count()
        elif case_id == 2:
            param = NewTestcaseV2._get_increase_station_count()
        elif case_id == 3:
            param = NewTestcaseV2._get_decrease_processing_time()
        elif case_id == 4:
            param = NewTestcaseV2._get_increase_processing_time()
        elif case_id == 5:
            param = NewTestcaseV2._get_decrease_setup_time()
        elif case_id == 6:
            param = NewTestcaseV2._get_increase_setup_time()
        elif case_id == 7:
            param = NewTestcaseV2._get_decrease_space_usage()
        elif case_id == 8:
            param = NewTestcaseV2._get_increase_space_usage()
        elif case_id == 9:
            param = NewTestcaseV2._get_baseline_case(n_orders=5)
        elif case_id == 10:
            param = NewTestcaseV2._get_baseline_case(n_orders=10)
        elif case_id == 11:
            param = NewTestcaseV2._get_baseline_case(n_orders=15)
        elif case_id == 12:
            param = NewTestcaseV2._get_baseline_case(n_orders=20)
        elif case_id == 13:
            param = NewTestcaseV2._get_baseline_case(n_orders=25)
        elif case_id == 14:
            param = NewTestcaseV2._get_baseline_case(n_orders=30)
        elif case_id == 15:
            param = NewTestcaseV2._get_baseline_case(n_orders=35)
        elif case_id == 16:
            param = NewTestcaseV2._get_baseline_case(n_orders=40)
        elif case_id == 999:
            param = NewTestcaseV2._get_company_case()
        else:
            raise ValueError(f"Unknown case_id: {case_id}")

        param["generated_at"] = time.strftime(
            "%Y-%m-%d %H:%M:%S", time.localtime(time.time())
        )

        with open(save_file_path, "wb") as f:
            pickle.dump(param, f, pickle.HIGHEST_PROTOCOL)
        return param

    @staticmethod
    def _get_company_case():
        df = pd.read_csv(
            os.path.join(os.path.dirname(__file__), "company_instance.csv")
        )
        n_stations = 7
        n_orders = len(df)
        n_periods = 100
        minute_per_period = 480
        I = range(n_orders)
        S = range(n_stations)

        param = {
            "n_orders": n_orders,
            "n_stations": n_stations,
            "n_periods": n_periods,
            "minute_per_period": minute_per_period,
            "D": {
                i: df["order_deadline"][i] * 480 for i in I
            },  # Different due date in minutes for each order
            "R": {
                (i, s): df["window_count"][i] * 10 for i in I for s in S
            },  # Means how much time would it need to complete i-th order at s-th station in minutes
            "A": {
                (i, s): 5 for i in I for s in S
            },  # Means the step up time in minutes for i-th order at s-th station
            "alpha": 1.0,  # Weight for early delivery penalty
            "beta": 1.0,  # Weight for late delivery penalty
            "P_penalty": {i: 1 for i in I},  # Penalty for early delivery
            "Q_penalty": {i: 1 for i in I},  # Penalty for late delivery
            "delta": [
                0,
                1,
                0,
                1,
                1,
                1,
                1,
            ],  # can directly transfer to next stage is delta[s] == 0
            "machine_groups": [[0, 1], [2, 3], [4], [5], [6]],
            "H": {g: 40 for g in range(5)},  # Capacity of each machine group
            "K": {(i, s): df["window_count"][i] * 0.2 for i in I for s in S},
            # Means how much space would it take to store i-th order at s-th station
            "M_val": minute_per_period,  # Big M value for binary indicator
        }

        # Technical constraints

        small_value = 1e-6

        for i in I:
            if i % 4 == 0:
                param["R"][(i, 0)] = small_value
                param["R"][(i, 2)] = small_value
                param["A"][(i, 0)] = 0
                param["A"][(i, 2)] = 0
                param["K"][(i, 0)] = 0
                param["K"][(i, 2)] = 0
            elif i % 4 == 1:
                param["R"][(i, 1)] = small_value
                param["R"][(i, 2)] = small_value
                param["A"][(i, 1)] = 0
                param["A"][(i, 2)] = 0
                param["K"][(i, 1)] = 0
                param["K"][(i, 2)] = 0
            elif i % 4 == 2:
                param["R"][(i, 0)] = small_value
                param["R"][(i, 3)] = small_value
                param["A"][(i, 0)] = 0
                param["A"][(i, 3)] = 0
                param["K"][(i, 0)] = 0
                param["K"][(i, 3)] = 0
            elif i % 4 == 3:
                param["R"][(i, 1)] = small_value
                param["R"][(i, 3)] = small_value
                param["A"][(i, 1)] = 0
                param["A"][(i, 3)] = 0
                param["K"][(i, 1)] = 0
                param["K"][(i, 3)] = 0
        return param

    @staticmethod
    def _get_baseline_case(n_orders: int = 25):
        n_stations = 3
        n_periods = 60
        minute_per_period = 480
        I = range(n_orders)
        S = range(n_stations)
        param = {
            "n_orders": n_orders,
            "n_stations": n_stations,
            "n_periods": n_periods,
            "minute_per_period": minute_per_period,
            "D": {
                i: random.randint(0, 10) * 480 for i in I
            },  # Different due date in minutes for each order
            "R": {
                (i, s): random.randint(120, 180) for i in I for s in S
            },  # Means how much time would it need to complete i-th order at s-th station in minutes
            "A": {
                (i, s): random.randint(10, 30) for i in I for s in S
            },  # Means the step up time in minutes for i-th order at s-th station
            "alpha": 1.0,  # Weight for early delivery penalty
            "beta": 1.0,  # Weight for late delivery penalty
            "P_penalty": {
                i: random.randint(10, 20) for i in I
            },  # Penalty for early delivery
            "Q_penalty": {
                i: random.randint(10, 20) for i in I
            },  # Penalty for late delivery
            "delta": [0, 1, 1],  # can directly transfer to next stage is delta[s] == 0
            "machine_groups": [[0, 1], [2]],
            "H": {
                g: random.randint(20, 25) for g in range(2)
            },  # Capacity of each machine group
            "K": {(i, s): random.randint(2, 5) for i in I for s in S},
            # Means how much space would it take to store i-th order at s-th station
            "M_val": minute_per_period,  # Big M value for binary indicator
        }

        # Technical constraints
        small_value = 1e-6
        for i in I:
            if i % 2 == 0:
                param["R"][(i, 0)] = small_value
                param["A"][(i, 0)] = 0
                param["K"][(i, 0)] = 0
            elif i % 2 == 1:
                param["R"][(i, 1)] = small_value
                param["A"][(i, 1)] = 0
                param["K"][(i, 1)] = 0
        return param

    def _get_decrease_station_count():
        raise NotImplementedError("Decrease station count not implemented yet.")
        n_orders = 15
        n_stations = 2
        n_periods = 60
        minute_per_period = 480
        I = range(n_orders)
        S = range(n_stations)
        param = {
            "n_orders": n_orders,
            "n_stations": n_stations,
            "n_periods": n_periods,
            "minute_per_period": minute_per_period,
            "D": {
                i: random.randint(0, 10) * 480 for i in I
            },  # Different due date in minutes for each order
            "R": {
                (i, s): random.randint(120, 180) for i in I for s in S
            },  # Means how much time would it need to complete i-th order at s-th station in minutes
            "A": {
                (i, s): random.randint(30, 60) for i in I for s in S
            },  # Means the step up time in minutes for i-th order at s-th station
            "alpha": 1.0,  # Weight for early delivery penalty
            "beta": 1.0,  # Weight for late delivery penalty
            "P_penalty": {
                i: random.randint(10, 20) for i in I
            },  # Penalty for early delivery
            "Q_penalty": {
                i: random.randint(10, 20) for i in I
            },  # Penalty for late delivery
            "delta": [0, 1],  # can directly transfer to next stage is delta[s] == 0
            "machine_groups": [[0, 1]],
            "H": {
                g: random.randint(20, 25) for g in range(1)
            },  # Capacity of each machine group
            "K": {(i, s): random.randint(2, 5) for i in I for s in S},
            # Means how much space would it take to store i-th order at s-th station
            "M_val": 20000000.0,  # Big M value for binary indicator
        }

        # Technical constraints
        small_value = 1e-6
        for i in I:
            if i % 2 == 0:
                param["R"][(i, 0)] = small_value
                param["A"][(i, 0)] = 0
                param["K"][(i, 0)] = 0
            elif i % 2 == 1:
                param["R"][(i, 1)] = small_value
                param["A"][(i, 1)] = 0
                param["K"][(i, 1)] = 0
        return param

    @staticmethod
    def _get_increase_station_count():
        raise NotImplementedError("Increase station count not implemented yet.")
        n_orders = 15
        n_stations = 5
        n_periods = 60
        minute_per_period = 480
        I = range(n_orders)
        S = range(n_stations)
        param = {
            "n_orders": n_orders,
            "n_stations": n_stations,
            "n_periods": n_periods,
            "minute_per_period": minute_per_period,
            "D": {
                i: random.randint(0, 10) * 480 for i in I
            },  # Different due date in minutes for each order
            "R": {
                (i, s): random.randint(120, 180) for i in I for s in S
            },  # Means how much time would it need to complete i-th order at s-th station in minutes
            "A": {
                (i, s): random.randint(30, 60) for i in I for s in S
            },  # Means the step up time in minutes for i-th order at s-th station
            "alpha": 1.0,  # Weight for early delivery penalty
            "beta": 1.0,  # Weight for late delivery penalty
            "P_penalty": {
                i: random.randint(10, 20) for i in I
            },  # Penalty for early delivery
            "Q_penalty": {
                i: random.randint(10, 20) for i in I
            },  # Penalty for late delivery
            "delta": [
                0,
                1,
                0,
                1,
                1,
            ],  # can directly transfer to next stage is delta[s] == 0
            "machine_groups": [[0, 1], [2, 3], [4]],
            "H": {
                g: random.randint(20, 25) for g in range(3)
            },  # Capacity of each machine group
            "K": {(i, s): random.randint(2, 5) for i in I for s in S},
            # Means how much space would it take to store i-th order at s-th station
            "M_val": 20000000.0,  # Big M value for binary indicator
        }

        # Technical constraints
        small_value = 1e-6
        for i in I:
            if i % 4 == 0:
                param["R"][(i, 0)] = small_value
                param["A"][(i, 0)] = 0
                param["K"][(i, 0)] = 0
                param["R"][(i, 2)] = small_value
                param["A"][(i, 2)] = 0
                param["K"][(i, 2)] = 0
            elif i % 4 == 1:
                param["R"][(i, 0)] = small_value
                param["A"][(i, 0)] = 0
                param["K"][(i, 0)] = 0
                param["R"][(i, 3)] = small_value
                param["A"][(i, 3)] = 0
                param["K"][(i, 3)] = 0
            elif i % 4 == 2:
                param["R"][(i, 1)] = small_value
                param["A"][(i, 1)] = 0
                param["K"][(i, 1)] = 0
                param["R"][(i, 2)] = small_value
                param["A"][(i, 2)] = 0
                param["K"][(i, 2)] = 0
            elif i % 4 == 3:
                param["R"][(i, 1)] = small_value
                param["A"][(i, 1)] = 0
                param["K"][(i, 1)] = 0
                param["R"][(i, 3)] = small_value
                param["A"][(i, 3)] = 0
                param["K"][(i, 3)] = 0
        return param

    @staticmethod
    def _get_decrease_processing_time():
        small_value = 1e-6
        param = NewTestcaseV2._get_baseline_case()
        for key in param["R"]:
            param["R"][key] = max(param["R"][key] // 2, small_value)
        return param

    @staticmethod
    def _get_increase_processing_time():
        param = NewTestcaseV2._get_baseline_case()
        for key in param["R"]:
            if param["R"][key] > 1e-6:
                param["R"][key] = int(round(param["R"][key] * 1.5))
        return param

    @staticmethod
    def _get_decrease_setup_time():
        param = NewTestcaseV2._get_baseline_case()
        for key in param["A"]:
            param["A"][key] = 0
        return param

    @staticmethod
    def _get_increase_setup_time():
        param = NewTestcaseV2._get_baseline_case()
        for key in param["A"]:
            param["A"][key] = int(round(param["A"][key] * 4))
        return param

    @staticmethod
    def _get_decrease_space_usage():
        param = NewTestcaseV2._get_baseline_case()
        for key in param["K"]:
            param["K"][key] = 0
        return param

    @staticmethod
    def _get_increase_space_usage():
        param = NewTestcaseV2._get_baseline_case()
        for key in param["K"]:
            param["K"][key] = int(round(param["K"][key] * 2))
        return param
