"""
=============================================================================
  Burnout & Focus Guardian — Logistic Regression AI Model
=============================================================================
  Purpose : Enhance the risk prediction capabilities by training a custom
            Logistic Regression model on synthetic time-series user data.
            Predicts binary outcome: 'burnout_probability' (0-1).

  Data:
    - Generates 1000 synthetic user check-in records.
    - Features: rolling_7d_sleep, rolling_7d_work, rolling_7d_stress.
    - Label: 1 if (sleep < 5 AND work > 10) OR (stress > 4), else 0.

  Author  : Burnout & Focus Guardian Engine
  Created : 2026-02-13
=============================================================================
"""

import math
import random
from typing import List, Tuple

# ───────────────────────────────────────────────────────────────────────────
#  LOGISTIC REGRESSION IMPLEMENTATION (Zero Dependency)
# ───────────────────────────────────────────────────────────────────────────

class LogisticRegression:
    def __init__(self, learning_rate=0.01, epochs=1000):
        self.lr = learning_rate
        self.epochs = epochs
        self.weights = []
        self.bias = 0.0

    def sigmoid(self, z):
        return 1 / (1 + math.exp(-z))

    def fit(self, X: List[List[float]], y: List[int]):
        """
        Train the model using Gradient Descent.
        X: List of feature vectors (e.g., [[7.0, 9.0, 2.0], ...])
        y: List of labels (0 or 1)
        """
        n_samples = len(X)
        n_features = len(X[0])
        self.weights = [0.0] * n_features
        self.bias = 0.0

        for _ in range(self.epochs):
            # Gradient accumulation
            dw = [0.0] * n_features
            db = 0.0

            for i in range(n_samples):
                linear_model = sum(w * x for w, x in zip(self.weights, X[i])) + self.bias
                y_predicted = self.sigmoid(linear_model)

                # Error
                error = y_predicted - y[i]

                # Update gradients
                for j in range(n_features):
                    dw[j] += error * X[i][j]
                db += error

            # Update parameters
            for j in range(n_features):
                self.weights[j] -= self.lr * (dw[j] / n_samples)
            self.bias -= self.lr * (db / n_samples)

    def predict_proba(self, X: List[List[float]]) -> List[float]:
        """Return probability (0-1) for each sample."""
        predictions = []
        for i in range(len(X)):
            linear_model = sum(w * x for w, x in zip(self.weights, X[i])) + self.bias
            predictions.append(self.sigmoid(linear_model))
        return predictions

    def predict(self, X: List[List[float]], threshold=0.5) -> List[int]:
        """Return class label (0 or 1)."""
        probas = self.predict_proba(X)
        return [1 if p >= threshold else 0 for p in probas]


# ───────────────────────────────────────────────────────────────────────────
#  SYNTHETIC DATA GENERATOR
# ───────────────────────────────────────────────────────────────────────────

def generate_synthetic_data(n_samples=500):
    """
    Generate synthetic data for training.
    Features: [avg_sleep_7d, avg_work_7d, avg_stress_7d]
    Label: 1 (Burnout) or 0 (Healthy)
    """
    X = []
    y = []

    for _ in range(n_samples):
        # Randomize realistic inputs
        sleep = random.uniform(4.0, 9.0)
        work = random.uniform(4.0, 12.0)
        stress = random.randint(1, 5)

        # Logic for 'ground truth' burnout label
        # Burnout if sleep is low AND work is high OR stress is extreme
        is_burnout = 0
        if (sleep < 6.0 and work > 9.5) or (stress >= 4 and work > 8.0):
            is_burnout = 1
        elif sleep < 5.0 and stress >= 3:
            is_burnout = 1

        # Add some noise/randomness
        if random.random() < 0.05:
            is_burnout = 1 - is_burnout

        X.append([sleep, work, stress])
        y.append(is_burnout)

    return X, y


# ───────────────────────────────────────────────────────────────────────────
#  MODEL WRAPPER
# ───────────────────────────────────────────────────────────────────────────

_model_instance = None

def get_trained_model():
    """
    Returns a singleton trained Logistic Regression model.
    Trains on first call.
    """
    global _model_instance
    if _model_instance is None:
        print("  [AI] Training Logistic Regression model on synthetic data...")
        X_train, y_train = generate_synthetic_data(n_samples=1000)
        model = LogisticRegression(learning_rate=0.05, epochs=1000)
        model.fit(X_train, y_train)
        _model_instance = model
        print("  [AI] Training complete.")
    return _model_instance

def predict_burnout_probability(avg_sleep_7d, avg_work_7d, avg_stress_7d) -> float:
    """
    Predict probability of burnout using the trained model.
    """
    model = get_trained_model() # ensures training
    X_input = [[avg_sleep_7d, avg_work_7d, avg_stress_7d]]
    prob = model.predict_proba(X_input)[0]
    return round(prob, 4)
