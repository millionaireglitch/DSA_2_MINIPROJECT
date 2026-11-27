import heapq
from collections import defaultdict, deque


class Graph:
    def __init__(self, directed=False):
        self.directed = directed
        self.adj = defaultdict(list)
        self.vertices = set()
        self.edges = []

    def add_edge(self, u, v, w=1):
        self.vertices.add(u)
        self.vertices.add(v)
        self.adj[u].append((v, w))
        self.edges.append((u, v, w))
        if not self.directed:
            self.adj[v].append((u, w))


def bfs(graph, start):
    visited = {start}
    q = deque([start])
    order = []
    while q:
        u = q.popleft()
        order.append(u)
        for v, _ in graph.adj[u]:
            if v not in visited:
                visited.add(v)
                q.append(v)
    return order


def dfs(graph, start):
    visited = set()
    order = []

    def _dfs(u):
        visited.add(u)
        order.append(u)
        for v, _ in graph.adj[u]:
            if v not in visited:
                _dfs(v)

    _dfs(start)
    return order


# Shortest Path (unweighted via BFS)
def shortest_path_unweighted(graph, start, target):
    if start == target:
        return [start]
    parent = {start: None}
    q = deque([start])
    while q:
        u = q.popleft()
        for v, _ in graph.adj[u]:
            if v not in parent:
                parent[v] = u
                if v == target:
                    path = []
                    curr = target
                    while curr is not None:
                        path.append(curr)
                        curr = parent[curr]
                    return path[::-1]
                q.append(v)
    return None


# Dijkstra's Shortest Path (non-negative weights)
def dijkstra(graph, start):
    dist = {v: float("inf") for v in graph.vertices}
    parent = {start: None}
    dist[start] = 0
    pq = [(0, start)]

    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w in graph.adj[u]:
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                parent[v] = u
                heapq.heappush(pq, (dist[v], v))
    return dist, parent


# Bellman-Ford Shortest Path (handles negative weights & detects negative cycles)
def bellman_ford(graph, start):
    dist = {v: float("inf") for v in graph.vertices}
    dist[start] = 0

    edge_list = list(graph.edges)
    if not graph.directed:
        edge_list.extend((v, u, w) for (u, v, w) in graph.edges)

    for _ in range(len(graph.vertices) - 1):
        updated = False
        for u, v, w in edge_list:
            if dist[u] != float("inf") and dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                updated = True
        if not updated:
            break

    for u, v, w in edge_list:
        if dist[u] != float("inf") and dist[u] + w < dist[v]:
            return dist, True  # negative cycle detected
    return dist, False


# Kruskal's MST (with Union-Find)
def kruskal_mst(graph):
    parent = {v: v for v in graph.vertices}
    rank = {v: 0 for v in graph.vertices}

    def find(x):
        if parent[x] != x:
            parent[x] = find(parent[x])
        return parent[x]

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra == rb:
            return False
        if rank[ra] < rank[rb]:
            ra, rb = rb, ra
        parent[rb] = ra
        if rank[ra] == rank[rb]:
            rank[ra] += 1
        return True

    mst = []
    total = 0
    for u, v, w in sorted(graph.edges, key=lambda e: e[2]):
        if union(u, v):
            mst.append((u, v, w))
            total += w
    return mst, total


# Prim's MST
def prims_mst(graph, start):
    visited = {start}
    mst = []
    total = 0
    pq = []
    for v, w in graph.adj[start]:
        heapq.heappush(pq, (w, start, v))

    while pq and len(visited) < len(graph.vertices):
        w, u, v = heapq.heappop(pq)
        if v in visited:
            continue
        visited.add(v)
        mst.append((u, v, w))
        total += w
        for nxt, nw in graph.adj[v]:
            if nxt not in visited:
                heapq.heappush(pq, (nw, v, nxt))
    return mst, total
