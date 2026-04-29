class TaskFrame:
    def __init__(self, operation, a=None, b=None):
        self.operation = operation
        self.a = a
        self.b = b

    def to_dict(self):
        return {
            "operation": self.operation,
            "a": self.a,
            "b": self.b
        }

class TopicStack:
    def __init__(self):
        self.stack = []

    def push(self, operation, a=None, b=None):
        # If the same operation is already pending, we could update it, 
        # but for Seraniai behavior, we push a new frame.
        new_frame = TaskFrame(operation, a, b)
        self.stack.append(new_frame)
        return new_frame

    def current(self):
        return self.stack[-1] if self.stack else None

    def pop(self):
        if self.stack:
            return self.stack.pop()
        return None

    def is_empty(self):
        return len(self.stack) == 0

    def get_summary(self):
        if self.is_empty():
            return "No pending tasks."
        return f"Pending tasks: {[f.operation for f in self.stack]}"

# Global Topic Stack
topic_stack = TopicStack()
