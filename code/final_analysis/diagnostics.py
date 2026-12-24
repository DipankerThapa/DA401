"""Exploratory diagnostics for Appendices B and D."""
import numpy as np
import pandas as pd
from scipy.optimize import brentq, minimize
from scipy.special import expit
from scipy.stats import chi2


def interaction_tests(data, nutrients):
    """Four disjoint category blocks give diagonal HC3 interaction covariance."""
    results = []
    for nutrient in nutrients:
        field = nutrient + "_g_per_100g_or_ml"
        statistic = 0.0
        groups = data.dropna(subset=[field]).groupby("category")
        for category, group in groups:
            organic = group.organic_cue.to_numpy()
            sugar = group.no_added_sugar_cue.to_numpy()
            design = np.column_stack((np.ones(len(group)), organic, sugar, organic * sugar))
            outcome = group[field].to_numpy()
            inverse = np.linalg.inv(design.T @ design)
            beta = inverse @ (design.T @ outcome)
            leverage = np.sum((design @ inverse) * design, axis=1)
            adjusted = (outcome - design @ beta) / (1 - leverage)
            variance = np.sum(((design @ inverse[:, 3]) * adjusted) ** 2)
            statistic += beta[3] ** 2 / variance
        df = len(groups)
        results.append(dict(nutrient=nutrient, wald_chi2=statistic, df=df,
                            p_value=chi2.sf(statistic, df)))
    return pd.DataFrame(results)


def yogurt_profile(data):
    """Firth fit and penalized likelihood-ratio limits for the sugar tag."""
    yogurt = data.loc[data.category == "yogurts"].copy()
    yogurt["worse"] = yogurt.nutriscore_grade.isin(["d", "e"])
    tags = ["organic_cue", "no_added_sugar_cue"]
    groups = yogurt.groupby(tags).worse.agg(["size", "sum"]).reset_index()
    design = np.column_stack((np.ones(len(groups)), groups[tags]))
    total = groups["size"].to_numpy()
    events = groups["sum"].to_numpy()

    def objective(beta):
        eta = design @ beta
        prob = expit(eta)
        weights = total * prob * (1 - prob)
        info = design.T @ (weights[:, None] * design)
        sign, logdet = np.linalg.slogdet(info)
        if sign <= 0:
            raise ArithmeticError("Singular penalized fit")
        likelihood = events @ eta - total @ np.logaddexp(0, eta)
        leverage = weights * np.sum((design @ np.linalg.inv(info)) * design, axis=1)
        score = design.T @ (events - total * prob + leverage * (0.5 - prob))
        return -likelihood - 0.5 * logdet, -score

    def fit(start, fixed=None):
        # Keep the full information penalty when profiling the fixed coefficient.
        def target(free):
            beta = free if fixed is None else np.r_[free, fixed]
            value, gradient = objective(beta)
            return value, gradient[:len(free)]

        result = minimize(target, start, jac=True, method="BFGS", options={"gtol": 1e-7})
        if not np.isfinite(result.fun) or np.max(np.abs(result.jac)) > 1e-5:
            raise ArithmeticError(result.message)
        return result

    full = fit([-4.5, 0, -1])
    center = full.x[2]

    def boundary(value):
        profile = fit(full.x[:2], value)
        return 2 * (profile.fun - full.fun) - chi2.ppf(0.95, 1)

    low = brentq(boundary, center - 10, center)
    high = brentq(boundary, center, center + 5)
    row = dict(n=len(yogurt), events=int(events.sum()), tagged=int(yogurt.no_added_sugar_cue.sum()),
               tagged_events=int(yogurt.loc[yogurt.no_added_sugar_cue == 1, "worse"].sum()),
               OR=np.exp(center), profile_low=np.exp(low), profile_high=np.exp(high))
    return pd.DataFrame([row])
