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
        n_periods = 5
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
            raise NotImplementedError("Medium case not implemented yet.")
        elif case_id == 2:
            raise NotImplementedError("Large case not implemented yet.")
        else:
            raise ValueError(f"Unknown case_id: {case_id}")

    @staticmethod
    def _get_small_case():
        n_orders = 5
        n_periods = 20
        n_stations = 5
        I = range(n_orders)
        S = range(n_stations)
        return {
            "n_orders": n_orders,
            "n_periods": n_periods,
            "n_stations": n_stations,
            "D": {i: i + 4 for i in I},  # Different due dates for each order
            "R": {
                (i, s): 15.0 for i in I for s in S
            },  # Means how much time would it need to complete i-th order at s-th station in minutes
            "T": {i: i % 2 for i in I},
            # Technical constraint for each order, 0 means it could be completed in station 1-1, 1 means it could be completed in station 1-2
            "H": {s: 75.0 for s in S},  # Maximum inventory level at each station
            "V": {
                (i, s): 10.0 for i in I for s in S
            },  # Volume of each order at each station
            "P_penalty": {i: 15.0 for i in I},  # Penalty for early delivery
            "Q_penalty": {i: 25.0 for i in I},  # Penalty for late delivery
        }
