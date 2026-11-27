# Two Pointers: find a pair in a sorted array that adds up to target
def two_pointers_sum(arr, target):
    left, right = 0, len(arr) - 1
    while left < right:
        s = arr[left] + arr[right]
        if s == target:
            return (left, right)
        elif s < target:
            left += 1
        else:
            right -= 1
    return None


# Sliding Window: maximum sum of any subarray of size k
def sliding_window_max_sum(arr, k):
    if k <= 0 or k > len(arr):
        return None
    window_sum = sum(arr[:k])
    best = window_sum
    for i in range(k, len(arr)):
        window_sum += arr[i] - arr[i - k]
        if window_sum > best:
            best = window_sum
    return best


# Prefix Sum: pref[i] = sum of arr[0..i-1]
def prefix_sum(arr):
    pref = [0] * (len(arr) + 1)
    for i in range(len(arr)):
        pref[i + 1] = pref[i] + arr[i]
    return pref


def range_sum(pref, left, right):
    return pref[right + 1] - pref[left]


# Suffix Sum: suff[i] = sum of arr[i..n-1]
def suffix_sum(arr):
    n = len(arr)
    suff = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        suff[i] = suff[i + 1] + arr[i]
    return suff


# Kadane's Algorithm: maximum contiguous subarray sum
def kadane_max_subarray(arr):
    if not arr:
        return 0
    curr_sum = arr[0]
    max_sum = arr[0]
    for x in arr[1:]:
        curr_sum = max(x, curr_sum + x)
        max_sum = max(max_sum, curr_sum)
    return max_sum


# Linear Search
def linear_search(arr, target):
    for i in range(len(arr)):
        if arr[i] == target:
            return i
    return -1


# Binary Search (sorted array)
def binary_search(arr, target):
    lo, hi = 0, len(arr) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
