# Recursion
def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n - 1)


def fibonacci(n, memo=None):
    if memo is None:
        memo = {}
    if n <= 1:
        return n
    if n not in memo:
        memo[n] = fibonacci(n - 1, memo) + fibonacci(n - 2, memo)
    return memo[n]


# Backtracking: Subsets
def subsets(nums):
    res = []
    curr = []

    def backtrack(i):
        if i == len(nums):
            res.append(list(curr))
            return
        backtrack(i + 1)
        curr.append(nums[i])
        backtrack(i + 1)
        curr.pop()

    backtrack(0)
    return res


# Backtracking: Permutations
def permutations(nums):
    res = []
    arr = list(nums)

    def backtrack(start):
        if start == len(arr):
            res.append(list(arr))
            return
        for i in range(start, len(arr)):
            arr[start], arr[i] = arr[i], arr[start]
            backtrack(start + 1)
            arr[start], arr[i] = arr[i], arr[start]

    backtrack(0)
    return res


# Backtracking: N-Queens
def n_queens(n):
    solutions = []
    cols = set()
    diag1 = set()
    diag2 = set()
    board = [["."] * n for _ in range(n)]

    def backtrack(r):
        if r == n:
            solutions.append(["".join(row) for row in board])
            return
        for c in range(n):
            if c in cols or (r - c) in diag1 or (r + c) in diag2:
                continue
            cols.add(c)
            diag1.add(r - c)
            diag2.add(r + c)
            board[r][c] = "Q"
            backtrack(r + 1)
            board[r][c] = "."
            cols.remove(c)
            diag1.remove(r - c)
            diag2.remove(r + c)

    backtrack(0)
    return solutions


# OOP: Encapsulation, Inheritance, and Polymorphism
class BankAccount:
    def __init__(self, owner, balance=0):
        self.owner = owner
        self.__balance = balance  # encapsulated private attribute

    def deposit(self, amount):
        if amount > 0:
            self.__balance += amount

    def withdraw(self, amount):
        if amount <= self.__balance:
            self.__balance -= amount
            return True
        return False

    def get_balance(self):
        return self.__balance

    def account_type(self):
        return "Standard Account"


class SavingsAccount(BankAccount):
    def __init__(self, owner, balance=0, interest_rate=0.04):
        super().__init__(owner, balance)
        self.interest_rate = interest_rate

    def add_interest(self):
        self.deposit(self.get_balance() * self.interest_rate)

    def account_type(self):  # polymorphism (method overriding)
        return "Savings Account"
