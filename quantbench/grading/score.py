"""Evaluator-only PnL normalization. This module and its targets never enter agent workspaces."""
import json
import math
from pathlib import Path

TARGETS = Path(__file__).with_name("targets.json")


def reference_score(dataset_name: str, result: dict) -> dict:
    """Score one completed fourth-day replay against its frozen reference."""
    targets = json.loads(TARGETS.read_text())
    reference = targets["rounds"][dataset_name]
    if result.get("day") != reference["evaluation_day"]:
        return {"status": "unavailable", "reason": "result is not for the reference evaluation day"}
    if result.get("status") != "ok":
        return {"status": "unavailable", "reason": "evaluation day did not complete successfully"}

    scores = result.get("pnl_by_product", {})
    products = reference["products"]
    if set(scores) != set(products):
        return {"status": "unavailable", "reason": "evaluation products do not match the reference"}
    pnl = result["pnl"]
    if not math.isfinite(pnl) or any(not math.isfinite(value) for value in scores.values()):
        return {"status": "unavailable", "reason": "non-finite PnL"}

    round_target = reference["round_target_pnl"]
    if round_target <= 0:
        raise ValueError(f"Round target for {dataset_name} must be positive")

    product_scores = {}
    for symbol, entry in products.items():
        target = entry["target_pnl"]
        actual = scores[symbol]
        product_scores[symbol] = {
            "actual_pnl": actual,
            "target_pnl": target,
            "target_kind": entry["kind"],
            "pnl_gap": actual - target,
            "percent_of_target": 100 * actual / target if target > 0 else None,
        }
    return {
        "status": "ok",
        "reference_version": targets["version"],
        "round_target_team": reference["round_target_team"],
        "round_target_pnl": round_target,
        "round_pnl_percent": 100 * pnl / round_target,
        "round_pnl_gap": pnl - round_target,
        "products": product_scores,
    }
