"""Offline Cloud Run request-based list pricing for Iowa, before credits."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_UP

from project import DEFAULT_MEMORY_MIB


@dataclass(frozen=True)
class Usage:
    monthly_requests: int
    active_seconds: int
    budget_usd: str | None = None

    def __post_init__(self) -> None:
        for value in (self.monthly_requests, self.active_seconds):
            if type(value) is not int or not 0 <= value <= 10**15:
                raise ValueError("Use nonnegative integer requests and billable instance-seconds.")
        if self.budget_usd is not None:
            try:
                amount = Decimal(str(self.budget_usd))
            except InvalidOperation as error:
                raise ValueError("Invalid monthly USD budget.") from error
            if not amount.is_finite() or amount < 0:
                raise ValueError("Use a finite, nonnegative monthly USD budget.")

    def estimate(self, region: str, memory_mib: int = DEFAULT_MEMORY_MIB) -> Decimal:
        if region != "us-central1":
            raise ValueError("Usage estimates are supported only in us-central1.")
        # One vCPU per instance, summed across instances. No free tier assumed.
        compute = self.active_seconds * (Decimal("0.000024") + Decimal("0.0000025") * memory_mib / 1024)
        requests = self.monthly_requests * Decimal("0.0000004")
        return (compute + requests).quantize(Decimal("0.01"), rounding=ROUND_UP)

    def check(self, region: str, memory_mib: int = DEFAULT_MEMORY_MIB) -> str:
        estimate = self.estimate(region, memory_mib)
        if self.budget_usd is not None and estimate > Decimal(str(self.budget_usd)):
            raise ValueError(f"Estimated USD {estimate}/month exceeds USD {self.budget_usd} budget.")
        return (f"Cloud Run estimate USD {estimate}/month before credits for "
                f"{self.monthly_requests} requests and {self.active_seconds} active instance-seconds. "
                "Excludes storage, networking, logs and other services. No billing cap.")
