"""Calculate 2023 Nutri-Score points using SPF FAQ v11 (17 March 2025), pp.27–32.
No missing-value defaults, estimates, category inference or product-data retrieval.
"""
from decimal import Decimal

# Official point thresholds; equality rules are handled in points().
T = {
    'energy': [335, 670, 1005, 1340, 1675, 2010, 2345, 2680, 3015, 3350],
    'sugars': [3.4, 6.8, 10, 14, 17, 20, 24, 27, 31, 34, 37, 41, 44, 48, 51],
    'saturated_fat': list(range(1, 11)),
    'salt': [i / 5 for i in range(1, 21)],
    'fiber': [3, 4.1, 5.2, 6.3, 7.4],
    'protein': [2.4, 4.8, 7.2, 9.6, 12, 14, 17],
    'fvl': [40, 60, 80, 80, 80],
    'sat_energy': list(range(120, 1201, 120)),
    'sat_ratio': [10, 16, 22, 28, 34, 40, 46, 52, 58, 64],
    'beverage_energy': [30, 90, 150, 210, 240, 270, 300, 330, 360, 390],
    'beverage_sugars': [0.5, 2, 3.5, 5, 6, 7, 8, 9, 10, 11],
    'beverage_protein': [1.2, 1.5, 1.8, 2.1, 2.4, 2.7, 3],
    'beverage_fvl': [40, 40, 60, 60, 80, 80]
}


def points(value, key):
    numeric_value = Decimal(str(value))
    if not numeric_value.is_finite() or numeric_value < 0:
        raise ValueError('Missing, nonfinite or negative input')
    return sum((numeric_value >= Decimal(str(t)) if key == 'sat_ratio' else numeric_value > Decimal(str(t)) for t in T[key]))


# Convert the numeric score to its branch-specific grade
def grade(score, branch='general'):
    grade_cutoffs = {
        'general': [0, 2, 10, 18],
        'cheese': [0, 2, 10, 18],
        'red_meat': [0, 2, 10, 18],
        'fat_nuts_seeds': [-6, 2, 10, 18],
        'beverage': [2, 6, 9]
    }
    labels = 'bcde' if branch == 'beverage' else 'abcde'
    return labels[sum((score > t for t in grade_cutoffs[branch]))]


def calculate(
    energy,
    sugars,
    saturated_fat,
    salt,
    fiber,
    protein,
    fvl,
    branch='general',
    fat=None,
    sweeteners=None
):
    if not 0 <= Decimal(str(fvl)) <= 100:
        raise ValueError('FVL outside 0–100%')
    # Missing protein is allowed only when the formula excludes its contribution.
    energy_key = 'beverage_energy' if branch == 'beverage' else 'energy'
    sugar_key = 'beverage_sugars' if branch == 'beverage' else 'sugars'
    energy_points = points(energy, energy_key)
    saturated_fat_points = points(saturated_fat, 'saturated_fat')
    if branch == 'fat_nuts_seeds':
        if fat is None or Decimal(str(fat)) <= 0:
            raise ValueError('Positive fat required for ratio')
        energy_points = points(Decimal(str(saturated_fat)) * 37, 'sat_energy')
        saturated_fat_points = points(
            Decimal(str(saturated_fat)) / Decimal(str(fat)) * 100,
            'sat_ratio'
        )
    negative_points = (
        energy_points
        + saturated_fat_points
        + points(sugars, sugar_key)
        + points(salt, 'salt')
    )
    if branch == 'beverage':
        if sweeteners not in (True, False):
            raise ValueError('Known sweetener status required')
        negative_points += 4 * int(sweeteners)
    include_protein = (
        branch in ('cheese', 'beverage')
        or negative_points < (7 if branch == 'fat_nuts_seeds' else 11)
    )
    fiber_points = points(fiber, 'fiber')
    fvl_points = points(fvl, 'beverage_fvl' if branch == 'beverage' else 'fvl')
    protein_points = points(
        protein,
        'beverage_protein' if branch == 'beverage' else 'protein'
    ) if include_protein else 0
    if branch == 'red_meat':
        protein_points = min(protein_points, 2)
    score = negative_points - fiber_points - fvl_points - protein_points
    return {
        'score': score,
        'grade': grade(score, branch),
        'negative_points': negative_points,
        'fiber_points': fiber_points,
        'fvl_points': fvl_points,
        'protein_points_used': protein_points,
        'protein_counted': include_protein
    }
