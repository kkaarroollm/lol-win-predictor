import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, log_expit
from sklearn.base import BaseEstimator, ClassifierMixin


class NonNegativeLogisticRegression(ClassifierMixin, BaseEstimator):
    """Logistic regression whose weights cannot go below zero.

    Every stat is a lead of blue over red, so a bigger lead should never lower
    the chance of blue. Plain logistic regression breaks that when stats overlap,
    for example kills are already part of gold.
    """

    def __init__(self, strength: float = 1.0):
        self.strength = strength

    def fit(self, x: np.ndarray, y: np.ndarray):
        x, y = np.asarray(x, dtype=float), np.asarray(y)
        self.classes_ = np.unique(y)
        sign = np.where(y == self.classes_[1], 1.0, -1.0)
        columns = x.shape[1]

        def loss(params: np.ndarray) -> tuple[float, np.ndarray]:
            weights, intercept = params[:-1], params[-1]
            margin = sign * (x @ weights + intercept)
            penalty = weights @ weights / (2 * self.strength)
            pull = -sign * expit(-margin)
            gradient = np.append(x.T @ pull + weights / self.strength, pull.sum())
            return -log_expit(margin).sum() + penalty, gradient

        bounds = [(0, None)] * columns + [(None, None)]
        result = minimize(
            loss, np.zeros(columns + 1), jac=True, method="L-BFGS-B", bounds=bounds
        )
        self.coef_ = result.x[np.newaxis, :-1]
        self.intercept_ = result.x[-1:]
        return self

    def predict_proba(self, x: np.ndarray) -> np.ndarray:
        blue = expit(np.asarray(x, dtype=float) @ self.coef_[0] + self.intercept_[0])
        return np.column_stack([1 - blue, blue])

    def predict(self, x: np.ndarray) -> np.ndarray:
        return self.classes_[(self.predict_proba(x)[:, 1] > 0.5).astype(int)]
