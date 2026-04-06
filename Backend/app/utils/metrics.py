def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(value, maximum))


def mean(values: list[float]) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)


def weighted_sum(values: dict[str, float], weights: dict[str, float]) -> float:
    total_weight = sum(weights.values())
    if total_weight <= 0:
        return 0.0
    return sum(values.get(key, 0.0) * weight for key, weight in weights.items()) / total_weight

