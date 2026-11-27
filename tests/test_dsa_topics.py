import unittest

from dsa_topics.arrays import (
    binary_search,
    kadane_max_subarray,
    linear_search,
    prefix_sum,
    range_sum,
    sliding_window_max_sum,
    suffix_sum,
    two_pointers_sum,
)
from dsa_topics.graphs import (
    Graph,
    bellman_ford,
    bfs,
    dfs,
    dijkstra,
    kruskal_mst,
    prims_mst,
    shortest_path_unweighted,
)
from dsa_topics.heaps import MaxHeap, MinHeap, build_max_heap, build_min_heap, heap_sort
from dsa_topics.linked_list import (
    LinkedList,
    LinkedQueue,
    Node,
    delete_alternate_nodes,
    find_cycle_start,
    find_middle,
    has_cycle_floyd,
)
from dsa_topics.recursion_oop import (
    BankAccount,
    SavingsAccount,
    factorial,
    fibonacci,
    n_queens,
    permutations,
    subsets,
)
from dsa_topics.sorting import bubble_sort, merge_sort, quick_sort
from dsa_topics.stack_queue import (
    Queue,
    Stack,
    monotonic_queue_max,
    monotonic_queue_min,
    one_query_sum,
)
from dsa_topics.trees import (
    AVLTree,
    BST,
    dfs_tree,
    inorder,
    level_order_bfs,
    postorder,
    preorder,
)


class TestDSATopics(unittest.TestCase):
    def test_arrays(self):
        self.assertEqual(two_pointers_sum([1, 2, 4, 7, 11], 15), (2, 4))
        self.assertEqual(sliding_window_max_sum([2, 1, 5, 1, 3, 2], 3), 9)
        pref = prefix_sum([1, 2, 3, 4])
        self.assertEqual(range_sum(pref, 1, 3), 9)
        self.assertEqual(suffix_sum([1, 2, 3, 4]), [10, 9, 7, 4, 0])
        self.assertEqual(kadane_max_subarray([-2, 1, -3, 4, -1, 2, 1, -5, 4]), 6)
        self.assertEqual(linear_search([5, 3, 8, 2], 8), 2)
        self.assertEqual(binary_search([1, 3, 5, 7, 9], 7), 3)

    def test_sorting(self):
        data = [5, 1, 4, 2, 8, -3, 2]
        for fn in (bubble_sort, merge_sort, quick_sort):
            self.assertEqual(fn(data), sorted(data))
            self.assertEqual(fn([]), [])
        # Ensure quick_sort handles large sorted input without RecursionError
        large_sorted = list(range(2000))
        self.assertEqual(quick_sort(large_sorted), large_sorted)

    def test_linked_list_floyd_and_queue(self):
        ll = LinkedList()
        for x in [1, 2, 3, 4, 5]:
            ll.append(x)
        self.assertEqual(find_middle(ll.head).val, 3)

        delete_alternate_nodes(ll.head)
        self.assertEqual(ll.to_list(), [1, 3, 5])

        n1, n2, n3, n4 = Node(1), Node(2), Node(3), Node(4)
        n1.next = n2
        n2.next = n3
        n3.next = n4
        self.assertFalse(has_cycle_floyd(n1))
        n4.next = n2
        self.assertTrue(has_cycle_floyd(n1))
        self.assertIs(find_cycle_start(n1), n2)

        lq = LinkedQueue()
        lq.enqueue(10)
        lq.enqueue(20)
        self.assertEqual(lq.peek(), 10)
        self.assertEqual(lq.dequeue(), 10)
        self.assertEqual(lq.dequeue(), 20)
        self.assertTrue(lq.is_empty())

    def test_stack_queue_one_query_monotonic(self):
        st = Stack()
        st.push(1)
        st.push(2)
        self.assertEqual(st.pop(), 2)
        self.assertEqual(st.peek(), 1)

        q = Queue()
        q.enqueue("a")
        q.enqueue("b")
        self.assertEqual(q.dequeue(), "a")
        self.assertEqual(q.peek(), "b")

        self.assertEqual(one_query_sum([5, 10, -3, 8, 2], 1, 3), 15)
        self.assertEqual(monotonic_queue_max([1, 3, -1, -3, 5, 3, 6, 7], 3), [3, 3, 5, 5, 6, 7])
        self.assertEqual(monotonic_queue_min([1, 3, -1, -3, 5, 3, 6, 7], 3), [-1, -3, -3, -3, 3, 3])

    def test_recursion_backtracking_oop(self):
        self.assertEqual(factorial(5), 120)
        self.assertEqual(fibonacci(10), 55)
        self.assertEqual(len(subsets([1, 2, 3])), 8)
        self.assertEqual(len(permutations([1, 2, 3])), 6)
        self.assertEqual(len(n_queens(4)), 2)

        acc = BankAccount("Sneha", 100)
        sav = SavingsAccount("Sneha", 100, 0.1)
        sav.add_interest()
        self.assertAlmostEqual(sav.get_balance(), 110.0)
        self.assertEqual(acc.account_type(), "Standard Account")
        self.assertEqual(sav.account_type(), "Savings Account")

    def test_heaps(self):
        nums = [9, 4, 7, 1, -2, 6]
        self.assertEqual(build_min_heap(nums)[0], -2)
        self.assertEqual(build_max_heap(nums)[0], 9)

        mn = MinHeap(nums)
        mn.push(-5)
        self.assertEqual(mn.pop(), -5)

        mx = MaxHeap(nums)
        mx.push(20)
        self.assertEqual(mx.pop(), 20)

        self.assertEqual(heap_sort(nums), sorted(nums))

    def test_trees_bst_and_avl(self):
        bst = BST()
        for x in [8, 3, 10, 1, 6, 14]:
            bst.insert(x)
        self.assertEqual(inorder(bst.root), [1, 3, 6, 8, 10, 14])
        self.assertEqual(preorder(bst.root), [8, 3, 1, 6, 10, 14])
        self.assertEqual(postorder(bst.root), [1, 6, 3, 14, 10, 8])
        self.assertEqual(level_order_bfs(bst.root), [[8], [3, 10], [1, 6, 14]])
        self.assertEqual(dfs_tree(bst.root), [8, 3, 1, 6, 10, 14])
        self.assertIsNotNone(bst.search(6))
        self.assertIsNone(bst.search(99))

        # Test all 4 AVL rotations: LL, RR, LR, RL
        for seq in ([30, 20, 10], [10, 20, 30], [30, 10, 20], [10, 30, 20]):
            avl = AVLTree()
            for x in seq:
                avl.insert(x)
            self.assertEqual(preorder(avl.root), [20, 10, 30])
            self.assertEqual(inorder(avl.root), [10, 20, 30])

    def test_graphs(self):
        g = Graph(directed=False)
        g.add_edge("A", "B", 1)
        g.add_edge("A", "C", 4)
        g.add_edge("B", "C", 2)
        g.add_edge("B", "D", 6)
        g.add_edge("C", "D", 3)

        self.assertEqual(bfs(g, "A")[0], "A")
        self.assertEqual(set(dfs(g, "A")), {"A", "B", "C", "D"})
        self.assertEqual(shortest_path_unweighted(g, "A", "D"), ["A", "B", "D"])

        dist, _ = dijkstra(g, "A")
        self.assertEqual(dist, {"A": 0, "B": 1, "C": 3, "D": 6})

        _, mst_k = kruskal_mst(g)
        _, mst_p = prims_mst(g, "A")
        self.assertEqual(mst_k, 6)
        self.assertEqual(mst_p, 6)

        dg = Graph(directed=True)
        dg.add_edge("S", "A", 4)
        dg.add_edge("A", "B", -2)
        bf_dist, neg_cycle = bellman_ford(dg, "S")
        self.assertFalse(neg_cycle)
        self.assertEqual(bf_dist["B"], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
