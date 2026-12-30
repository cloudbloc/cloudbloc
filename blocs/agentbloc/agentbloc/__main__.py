from . import load_adapter

if __name__ == "__main__":
    try:
        from .runtime.approvals import review
    except ModuleNotFoundError as exc:
        if exc.name != "agentbloc.runtime":
            raise
        raise SystemExit("Run operator commands inside the adapter container.") from None
    review(load_adapter())
