class Node:
    def __init__(self, val, next=None):
        self.val = val
        self.next = next


class LinkedList:
    def __init__(self):
        self.head = None

    def append(self, val):
        node = Node(val)
        if self.head is None:
            self.head = node
            return
        curr = self.head
        while curr.next is not None:
            curr = curr.next
        curr.next = node

    def to_list(self):
        out = []
        curr = self.head
        while curr is not None:
            out.append(curr.val)
            curr = curr.next
        return out


# Slow and Fast Pointer: find middle node using .next and .next.next
def find_middle(head):
    slow = head
    fast = head
    while fast is not None and fast.next is not None:
        slow = slow.next
        fast = fast.next.next
    return slow


# Delete every alternate node using .next and .next.next
def delete_alternate_nodes(head):
    curr = head
    while curr is not None and curr.next is not None:
        curr.next = curr.next.next
        curr = curr.next
    return head


# Floyd's Cycle Detection (Tortoise and Hare)
def has_cycle_floyd(head):
    slow = head
    fast = head
    while fast is not None and fast.next is not None:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            return True
    return False


def find_cycle_start(head):
    slow = head
    fast = head
    while fast is not None and fast.next is not None:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            ptr = head
            while ptr is not slow:
                ptr = ptr.next
                slow = slow.next
            return ptr
    return None


# Linked List in Queue (FIFO queue using Node.next)
class LinkedQueue:
    def __init__(self):
        self.front = None
        self.rear = None

    def enqueue(self, val):
        node = Node(val)
        if self.rear is None:
            self.front = self.rear = node
            return
        self.rear.next = node
        self.rear = node

    def dequeue(self):
        if self.front is None:
            raise IndexError("Queue is empty")
        val = self.front.val
        self.front = self.front.next
        if self.front is None:
            self.rear = None
        return val

    def peek(self):
        if self.front is None:
            raise IndexError("Queue is empty")
        return self.front.val

    def is_empty(self):
        return self.front is None
