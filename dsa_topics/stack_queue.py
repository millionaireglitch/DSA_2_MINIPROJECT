from collections import deque


# Stack (LIFO)
class Stack:
    def __init__(self):
        self.items = []

    def push(self, val):
        self.items.append(val)

    def pop(self):
        if not self.items:
            raise IndexError("Stack is empty")
        return self.items.pop()

    def peek(self):
        if not self.items:
            raise IndexError("Stack is empty")
        return self.items[-1]

    def is_empty(self):
        return len(self.items) == 0


# Queue (FIFO)
class Queue:
    def __init__(self):
        self.items = deque()

    def enqueue(self, val):
        self.items.append(val)

    def dequeue(self):
        if not self.items:
            raise IndexError("Queue is empty")
        return self.items.popleft()

    def peek(self):
        if not self.items:
            raise IndexError("Queue is empty")
        return self.items[0]

    def is_empty(self):
        return len(self.items) == 0


# One Query (O(1) range sum query using prefix sums)
def one_query_sum(arr, left, right):
    pref = [0] * (len(arr) + 1)
    for i in range(len(arr)):
        pref[i + 1] = pref[i] + arr[i]
    return pref[right + 1] - pref[left]


# Monotonic Queue: sliding window maximum in O(n)
def monotonic_queue_max(arr, k):
    if k <= 0 or k > len(arr):
        return []
    dq = deque()  # stores indices in decreasing order of arr[idx]
    ans = []
    for i in range(len(arr)):
        while dq and dq[0] <= i - k:
            dq.popleft()
        while dq and arr[dq[-1]] <= arr[i]:
            dq.pop()
        dq.append(i)
        if i >= k - 1:
            ans.append(arr[dq[0]])
    return ans


# Monotonic Queue: sliding window minimum in O(n)
def monotonic_queue_min(arr, k):
    if k <= 0 or k > len(arr):
        return []
    dq = deque()  # stores indices in increasing order of arr[idx]
    ans = []
    for i in range(len(arr)):
        while dq and dq[0] <= i - k:
            dq.popleft()
        while dq and arr[dq[-1]] >= arr[i]:
            dq.pop()
        dq.append(i)
        if i >= k - 1:
            ans.append(arr[dq[0]])
    return ans
