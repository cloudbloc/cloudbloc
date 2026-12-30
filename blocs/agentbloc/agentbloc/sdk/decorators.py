import inspect
from collections.abc import Callable


def tool(handler: Callable | None = None, *, approval_required: bool = False):
    """Expose a synchronous instance method using its name, docstring and hints."""
    if type(approval_required) is not bool:
        raise TypeError("approval_required must be a boolean")

    def mark(method: Callable) -> Callable:
        if not inspect.isfunction(method) or hasattr(method, "_agentbloc_approval"):
            raise TypeError("Apply @tool once to an instance method")
        method._agentbloc_approval = approval_required
        return method

    return mark if handler is None else mark(handler)
