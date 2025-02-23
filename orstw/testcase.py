# testcase.py
class TestCase:
    @staticmethod
    def get_sample_data():
        n_orders = 2
        n_periods = 5
        n_stations = 3
        n_products = 2
        I = range(n_orders)
        data = {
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
        return data
