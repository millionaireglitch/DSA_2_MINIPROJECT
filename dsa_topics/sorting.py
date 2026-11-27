# Bubble Sort
def bubble_sort(arr):
    a = list(arr)
    n = len(a)
    for i in range(n):
        swapped = False
        for j in range(0, n - i - 1):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                swapped = True
        if not swapped:
            break
    return a


# Merge Sort
def merge_sort(arr):
    if len(arr) <= 1:
        return list(arr)
    mid = len(arr) // 2
    left = merge_sort(arr[:mid])
    right = merge_sort(arr[mid:])
    return _merge(left, right)


def _merge(left, right):
    res = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            res.append(left[i])
            i += 1
        else:
            res.append(right[j])
            j += 1
    res.extend(left[i:])
    res.extend(right[j:])
    return res


# Quick Sort
def quick_sort(arr):
    a = list(arr)
    _quicksort(a, 0, len(a) - 1)
    return a


def _quicksort(a, lo, hi):
    while lo < hi:
        p = _partition(a, lo, hi)
        if p - lo < hi - p:
            _quicksort(a, lo, p - 1)
            lo = p + 1
        else:
            _quicksort(a, p + 1, hi)
            hi = p - 1


def _partition(a, lo, hi):
    mid = (lo + hi) // 2
    a[mid], a[hi] = a[hi], a[mid]  # middle element as pivot avoids O(n^2) on sorted input
    pivot = a[hi]
    i = lo
    for j in range(lo, hi):
        if a[j] <= pivot:
            a[i], a[j] = a[j], a[i]
            i += 1
    a[i], a[hi] = a[hi], a[i]
    return i
