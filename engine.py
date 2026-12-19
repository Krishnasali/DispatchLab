"""Capacitated depot routing in a flat, Euclidean service area."""
from functools import lru_cache
from math import hypot, isfinite


def validate(payload):
    points = payload.get("points")
    capacity = payload.get("capacity")
    if type(capacity) is not int or not 1 <= capacity <= 200:
        raise ValueError("Capacity must be an integer from 1 to 200.")
    if not isinstance(points, list) or not 1 <= len(points) <= 50:
        raise ValueError("Choose between 1 and 50 stops.")
    positions, demand = [(10, 6)], [0]
    for point in points:
        if not isinstance(point, dict):
            raise ValueError("Each stop needs x, y and demand.")
        x, y, units = point['x'], point['y'], point['demand']
        if not all(type(v) in (float, int) and isfinite(v) for v in (x, y)):
            raise ValueError("Coordinates must be finite numbers.")
        if not (0 <= x <= 20 and 0 <= y <= 12):
            raise ValueError("Stop outside service area.")
        if type(units) is not int or not 1 <= units <= capacity:
            raise ValueError("Demand must be a positive integer within trip capacity.")
        positions.append((x, y))
        demand.append(units)
    dist = [[hypot(x-a, y-b) for a, b in positions] for x, y in positions]
    return capacity, demand, dist


def length(route, d):
    return sum(d[i][j] for i, j in zip([0]+route, route+[0]))


def sequential(cap, demand):
    routes = [[]]
    load = 0
    for i in range(1, len(demand)):
        if load + demand[i] > cap:
            routes.append([])
            load = 0
        routes[-1].append(i)
        load += demand[i]
    return routes


def exact(cap, demand, d):
    """Compute each feasible depot tour, then solve the set partition."""
    n = len(demand)-1

    def members(mask):
        while mask:
            bit = mask & -mask
            yield bit.bit_length()
            mask ^= bit

    @lru_cache(None)
    def path(mask, last):
        rest = mask ^ (1 << (last-1))
        if not rest:
            return d[0][last], [last]
        cost, order = min((cost + d[i][last], order)
                          for i in members(rest)
                          for cost, order in [path(rest, i)])
        return cost, order+[last]

    tours = {}
    for mask in range(1, 1 << n):
        if sum(demand[i] for i in members(mask)) <= cap:
            tours[mask] = min((cost+d[i][0], order)
                              for i in members(mask)
                              for cost, order in [path(mask, i)])

    @lru_cache(None)
    def partition(mask):
        if not mask:
            return 0, []
        # Require the lowest remaining bit in the next trip to avoid permutations.
        anchor = mask & -mask
        subset, best = mask, (float('inf'), [])
        while subset:
            if subset & anchor and subset in tours:
                cost, route = tours[subset]
                rest, routes = partition(mask ^ subset)
                if cost+rest < best[0]:
                    best = cost+rest, [route]+routes
            subset = (subset-1) & mask
        return best

    return partition((1 << n)-1)[1]


def savings(cap, demand, d):
    """Parallel Clarke–Wright construction with reversible route endpoints."""
    routes = [[i] for i in range(1, len(demand))]
    pairs = sorted(((d[0][i]+d[0][j]-d[i][j], i, j)
                    for i in range(1, len(demand)) for j in range(1, i)), reverse=True)
    for _, i, j in pairs:
        left = next((r for r in routes if i in (r[0], r[-1])), None)
        right = next((r for r in routes if j in (r[0], r[-1])), None)
        if not left or not right or left is right:
            continue
        if sum(demand[k] for k in left+right) > cap:
            continue
        routes.remove(left)
        routes.remove(right)
        routes.append((left if left[-1] == i else left[::-1]) +
                      (right if right[0] == j else right[::-1]))
    return routes


def improve(routes, cap, demand, d):
    """Best improving segment reversal or inter-trip relocation per iteration."""
    for _ in range(120):
        best, move = 1e-9, None
        loads = [sum(demand[k] for k in r) for r in routes]
        for i, r in enumerate(routes):
            chain = [0]+r+[0]
            for a, v in enumerate(r):
                u, w = chain[a], chain[a+2]
                for b in range(a+1, len(r)):
                    p, q = r[b], chain[b+2]
                    gain = d[u][v]+d[p][q]-d[u][p]-d[v][q]
                    if gain > best:
                        best, move = gain, (i, a, i, b)
                for j, target in enumerate(routes):
                    if i == j or loads[j]+demand[v] > cap:
                        continue
                    for b, (p, q) in enumerate(zip([0]+target, target+[0])):
                        gain = d[u][v]+d[v][w]-d[u][w]+d[p][q]-d[p][v]-d[v][q]
                        if gain > best:
                            best, move = gain, (i, a, j, b)
        if not move:
            break
        i, a, j, b = move
        if i == j:
            routes[i][a:b+1] = reversed(routes[i][a:b+1])
        else:
            routes[j].insert(b, routes[i].pop(a))
            if not routes[i]:
                routes.pop(i)
    return routes


def run(payload):
    cap, demand, d = validate(payload)
    base = sequential(cap, demand)
    method = payload.get('method', 'auto')
    if method not in ('auto', 'heuristic'):
        raise ValueError('Choose auto or heuristic.')
    optimal = method == 'auto' and len(demand)-1 <= 10

    def total(routes):
        return sum(length(r, d) for r in routes)

    if optimal:
        result = exact(cap, demand, d)
    else:
        result = min(base, improve(savings(cap, demand, d), cap, demand, d),
                     improve([r[:] for r in base], cap, demand, d), key=total)
    distance, baseline = total(result), total(base)
    return dict(optimal=optimal, baseline=baseline, original=base, distance=distance,
                saved=max(0, 1-distance/baseline) if baseline else 0,
                routes=[dict(stops=r, load=sum(demand[i] for i in r), km=length(r, d))
                        for r in result])
