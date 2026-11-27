# Heapify helpers
def heapify_min(arr, n, i):
    smallest = i
    left = 2 * i + 1
    right = 2 * i + 2
    if left < n and arr[left] < arr[smallest]:
        smallest = left
    if right < n and arr[right] < arr[smallest]:
        smallest = right
    if smallest != i:
        arr[i], arr[smallest] = arr[smallest], arr[i]
        heapify_min(arr, n, smallest)


def heapify_max(arr, n, i):
    largest = i
    left = 2 * i + 1
    right = 2 * i + 2
    if left < n and arr[left] > arr[largest]:
        largest = left
    if right < n and arr[right] > arr[largest]:
        largest = right
    if largest != i:
        arr[i], arr[largest] = arr[largest], arr[i]
        heapify_max(arr, n, largest)


def build_min_heap(arr):
    a = list(arr)
    for i in range(len(a) // 2 - 1, -1, -1):
        heapify_min(a, len(a), i)
    return a


def build_max_heap(arr):
    a = list(arr)
    for i in range(len(a) // 2 - 1, -1, -1):
        heapify_max(a, len(a), i)
    return a


# Min Heap
class MinHeap:
    def __init__(self, items=()):
        self.heap = build_min_heap(items)

    def push(self, val):
        self.heap.append(val)
        i = len(self.heap) - 1
        while i > 0:
            parent = (i - 1) // 2
            if self.heap[i] < self.heap[parent]:
                self.heap[i], self.heap[parent] = self.heap[parent], self.heap[i]
                i = parent
            else:
                break

    def pop(self):
        if not self.heap:
            raise IndexError("Heap is empty")
        top = self.heap[0]
        last = self.heap.pop()
        if self.heap:
            self.heap[0] = last
            heapify_min(self.heap, len(self.heap), 0)
        return top

    def peek(self):
        if not self.heap:
            raise IndexError("Heap is empty")
        return self.heap[0]


# Max Heap
class MaxHeap:
    def __init__(self, items=()):
        self.heap = build_max_heap(items)

    def push(self, val):
        self.heap.append(val)
        i = len(self.heap) - 1
        while i > 0:
            parent = (i - 1) // 2
            if self.heap[i] > self.heap[parent]:
                self.heap[i], self.heap[parent] = self.heap[parent], self.heap[i]
                i = parent
            else:
                break

    def pop(self):
        if not self.heap:
            raise IndexError("Heap is empty")
        top = self.heap[0]
        last = self.heap.pop()
        if self.heap:
            self.heap[0] = last
            heapify_max(self.heap, len(self.heap), 0)
        return top

    def peek(self):
        if not self.heap:
            raise IndexError("Heap is empty")
        return self.heap[0]


# Heapsort (ascending using max-heap)
def heap_sort(arr):
    a = list(arr)
    n = len(a)
    for i in range(n // 2 - 1, -1, -1):
        heapify_max(a, n, i)
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        heapify_max(a, end, 0)
    return a
