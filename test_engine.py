import itertools
import random
import unittest

from engine import run, length, validate


def scenario(n, capacity=10):
    rng = random.Random(n)
    return dict(points=[dict(x=rng.random()*20, y=rng.random()*12, demand=rng.randint(1, 6))
                        for _ in range(n)], capacity=capacity)


class TestRouting(unittest.TestCase):
    def test_exact_vs_exhaustive(self):
        case = scenario(6)
        cap, demand, d = validate(case)
        best = float("inf")
        # Enumerate every stop order and every possible set of trip breaks.
        for order in itertools.permutations(range(1, 7)):
            for mask in range(32):
                trips = [[order[0]]]
                for i, stop in enumerate(order[1:]):
                    if mask & (1 << i):
                        trips.append([])
                    trips[-1].append(stop)
                if all(sum(demand[i] for i in r) <= cap for r in trips):
                    best = min(best, sum(length(r,d) for r in trips))
        answer = run(case)
        self.assertTrue(answer['optimal'])
        self.assertAlmostEqual(answer['distance'], best)

    def test_feasibility_and_baseline(self):
        for n in (1, 5, 10, 11, 18, 30, 50):
            result = run(scenario(n))
            routes = result['routes']
            self.assertEqual(sorted(i for r in routes for i in r['stops']), list(range(1,n+1)))
            self.assertTrue(all(0 < r['load'] <= 10 for r in routes))
            self.assertLessEqual(result['distance'], result['baseline']+1e-8)

    def test_infeasible(self):
        with self.assertRaises(ValueError):
            run(scenario(8,1))

    def test_zero_distance(self):
        case = dict(points=[dict(x=10, y=6, demand=1)], capacity=1)
        self.assertEqual(run(case)['saved'], 0)

    def test_optimum_bounds_heuristic(self):
        for n in range(3, 11):
            case = scenario(n)
            cost = run(case)['distance']
            self.assertLessEqual(cost, run(dict(case,method='heuristic'))['distance']+1e-8)

    def test_invalid_numbers(self):
        case = scenario(3)
        case['points'][0]['x'] = float('nan')
        with self.assertRaises(ValueError):
            run(case)


if __name__ == '__main__':
    unittest.main()
