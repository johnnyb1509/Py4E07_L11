"""Ordinary least squares with a linear trend and a 52-week seasonal cycle."""
from math import cos, pi, sin

HOLDOUT = 12
BUFFER = 0.15


def features(index):
    angle = 2 * pi * index / 52
    return (1.0, index / 52, sin(angle), cos(angle))


def fit(observations):
    # Small, fixed design matrix. Solve (X transpose X) beta = X transpose y.
    design = [features(index) for index in range(len(observations))]
    size = len(design[0])
    matrix = [
        [sum(row[i] * row[j] for row in design) for j in range(size)]
        + [sum(row[i] * value for row, value in zip(design, observations))]
        for i in range(size)
    ]
    for i in range(size):
        pivot = max(range(i, size), key=lambda j: abs(matrix[j][i]))
        matrix[i], matrix[pivot] = matrix[pivot], matrix[i]
        divisor = matrix[i][i]
        if abs(divisor) < 1e-10:
            raise ValueError("Forecast design matrix is singular")
        matrix[i] = [value / divisor for value in matrix[i]]
        for j in range(size):
            if j != i:
                weight = matrix[j][i]
                matrix[j] = [value - weight * base for value, base in zip(matrix[j], matrix[i])]
    return [row[-1] for row in matrix]


def predict(coefficients, index):
    return max(0, sum(weight * value for weight, value in zip(coefficients, features(index))))


def evaluate(observations):
    split = len(observations) - HOLDOUT
    train = observations[:split]
    actual = observations[split:]
    coefficients = fit(train)
    # Both forecasts use only information available at the same cutoff.
    model = [predict(coefficients, index) for index in range(split, len(observations))]
    baseline = [sum(train[-4:]) / 4] * HOLDOUT
    return {"actual": actual, "model": model, "baseline": baseline}


def mae(actual, predicted):
    return sum(abs(y - estimate) for y, estimate in zip(actual, predicted)) / len(actual)
