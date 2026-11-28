from pathlib import Path
from typing import Any, Dict, List, Optional

from adal.cli import predict_listing
from adal.price import load_prices
from adal.registry import load_registry


class AdalPipeline:
    def __init__(
        self,
        registry_path: str = "data/registry.csv",
        prices_path: str = "data/market_prices.csv",
        model_path: str = "models/payment_classifier.pkl",
    ) -> None:
        self.registry_path = registry_path
        self.prices_path = prices_path
        self.model_path = model_path
        self.registry = load_registry(registry_path) if Path(registry_path).exists() else []
        self.prices = load_prices(prices_path) if Path(prices_path).exists() else []

    def score_listing(self, listing: Dict[str, Any]) -> Dict[str, Any]:
        return predict_listing(listing, self.registry, self.prices, model_path=self.model_path)

    def score_batch(self, listings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [self.score_listing(item) for item in listings]


def run_pipeline(
    listing: Dict[str, Any],
    registry_path: str = "data/registry.csv",
    prices_path: str = "data/market_prices.csv",
    model_path: str = "models/payment_classifier.pkl",
) -> Dict[str, Any]:
    return AdalPipeline(
        registry_path=registry_path,
        prices_path=prices_path,
        model_path=model_path,
    ).score_listing(listing)
