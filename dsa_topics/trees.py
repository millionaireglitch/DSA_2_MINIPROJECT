from collections import deque


class TreeNode:
    def __init__(self, val):
        self.val = val
        self.left = None
        self.right = None
        self.height = 1


# Tree Traversals: In-order, Pre-order, Post-order, Level-order BFS, DFS
def inorder(root, out=None):
    if out is None:
        out = []
    if root is not None:
        inorder(root.left, out)
        out.append(root.val)
        inorder(root.right, out)
    return out


def preorder(root, out=None):
    if out is None:
        out = []
    if root is not None:
        out.append(root.val)
        preorder(root.left, out)
        preorder(root.right, out)
    return out


def postorder(root, out=None):
    if out is None:
        out = []
    if root is not None:
        postorder(root.left, out)
        postorder(root.right, out)
        out.append(root.val)
    return out


def level_order_bfs(root):
    if root is None:
        return []
    res = []
    q = deque([root])
    while q:
        level = []
        for _ in range(len(q)):
            node = q.popleft()
            level.append(node.val)
            if node.left is not None:
                q.append(node.left)
            if node.right is not None:
                q.append(node.right)
        res.append(level)
    return res


def dfs_tree(root):
    if root is None:
        return []
    res = []
    stack = [root]
    while stack:
        node = stack.pop()
        res.append(node.val)
        if node.right is not None:
            stack.append(node.right)
        if node.left is not None:
            stack.append(node.left)
    return res


# Binary Search Tree (BST)
class BST:
    def __init__(self):
        self.root = None

    def insert(self, key):
        if self.root is None:
            self.root = TreeNode(key)
            return
        curr = self.root
        while True:
            if key < curr.val:
                if curr.left is None:
                    curr.left = TreeNode(key)
                    return
                curr = curr.left
            elif key > curr.val:
                if curr.right is None:
                    curr.right = TreeNode(key)
                    return
                curr = curr.right
            else:
                return

    def search(self, key):
        curr = self.root
        while curr is not None:
            if key == curr.val:
                return curr
            curr = curr.left if key < curr.val else curr.right
        return None


# AVL Tree with LL, RR, LR, RL rotations
class AVLTree:
    def __init__(self):
        self.root = None

    def _height(self, node):
        return node.height if node is not None else 0

    def _balance(self, node):
        return self._height(node.left) - self._height(node.right) if node else 0

    def _right_rotate(self, y):
        x = y.left
        t2 = x.right
        x.right = y
        y.left = t2
        y.height = 1 + max(self._height(y.left), self._height(y.right))
        x.height = 1 + max(self._height(x.left), self._height(x.right))
        return x

    def _left_rotate(self, x):
        y = x.right
        t2 = y.left
        y.left = x
        x.right = t2
        x.height = 1 + max(self._height(x.left), self._height(x.right))
        y.height = 1 + max(self._height(y.left), self._height(y.right))
        return y

    def insert(self, key):
        self.root = self._insert(self.root, key)

    def _insert(self, node, key):
        if node is None:
            return TreeNode(key)
        if key < node.val:
            node.left = self._insert(node.left, key)
        elif key > node.val:
            node.right = self._insert(node.right, key)
        else:
            return node

        node.height = 1 + max(self._height(node.left), self._height(node.right))
        bf = self._balance(node)

        # LL Case
        if bf > 1 and key < node.left.val:
            return self._right_rotate(node)
        # RR Case
        if bf < -1 and key > node.right.val:
            return self._left_rotate(node)
        # LR Case
        if bf > 1 and key > node.left.val:
            node.left = self._left_rotate(node.left)
            return self._right_rotate(node)
        # RL Case
        if bf < -1 and key < node.right.val:
            node.right = self._right_rotate(node.right)
            return self._left_rotate(node)

        return node

    def search(self, key):
        curr = self.root
        while curr is not None:
            if key == curr.val:
                return curr
            curr = curr.left if key < curr.val else curr.right
        return None
