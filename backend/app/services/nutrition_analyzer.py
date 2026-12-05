from typing import List, Tuple

from app.schemas.product import (
    NormalizedProduct,
    NutrientIndicator,
    NutrientValue,
    NutritionalAssessment,
)

# Consumer-awareness ingredient markers (non-diagnostic, informational only)
_NOTABLE_INGREDIENT_PATTERNS: List[Tuple[str, str]] = [
    ("palm oil", "Contains palm oil (high in saturated fat compared to many liquid vegetable oils)."),
    ("palmolein", "Contains palmolein (palm oil fraction; relatively high in saturated fat)."),
    (
        "partially hydrogenated",
        "Mentions partially hydrogenated oil, which can be a source of industrial trans fats.",
    ),
    (
        "hydrogenated vegetable oil",
        "Mentions hydrogenated vegetable oil; check trans fat and saturated fat values on the label.",
    ),
    (
        "high fructose corn syrup",
        "Contains high fructose corn syrup (added concentrated sweetener).",
    ),
    ("invert sugar", "Contains invert sugar syrup (added free sugar)."),
    ("liquid glucose", "Contains liquid glucose / glucose syrup (added sugar)."),
    ("maltodextrin", "Contains maltodextrin (refined starch-derived carbohydrate)."),
    ("monosodium glutamate", "Contains monosodium glutamate (MSG / flavour enhancer E621)."),
    ("aspartame", "Contains aspartame (non-nutritive artificial sweetener)."),
    ("sucralose", "Contains sucralose (non-nutritive artificial sweetener)."),
    ("acesulfame", "Contains acesulfame potassium (non-nutritive artificial sweetener)."),
    ("sodium benzoate", "Contains sodium benzoate (preservative E211)."),
    ("tartrazine", "Contains tartrazine (synthetic food colour E102)."),
]


class NutritionAnalyzerService:
    """
    Deterministic, rule-based nutritional assessment engine.

    Reference thresholds are evaluated per 100g/100ml of product using transparent
    WHO / FSSAI / FSA-aligned packaged food guidelines. Missing values are always
    marked 'unavailable' and never treated as zero.
    """

    METHODOLOGY = (
        "Deterministic per-100g/100ml threshold evaluation aligned with general packaged-food "
        "consumer guidance (FSSAI/WHO/FSA reference bands). Missing values remain 'unavailable' "
        "and are excluded from scoring. Not a medical diagnosis."
    )

    @staticmethod
    def _eval_threshold(
        nutrient_key: str,
        label: str,
        nv: NutrientValue,
        low_max: float,
        moderate_max: float,
        low_msg: str,
        mod_msg: str,
        high_msg: str,
    ) -> NutrientIndicator:
        if not nv.available or nv.value is None:
            return NutrientIndicator(
                nutrient=nutrient_key,
                label=label,
                value=None,
                unit=nv.unit,
                status="unavailable",
                reason=f"{label} data is unavailable on the source label.",
            )

        val = nv.value
        if val <= low_max:
            status = "low"
            reason = low_msg.format(val=val, unit=nv.unit)
        elif val <= moderate_max:
            status = "moderate"
            reason = mod_msg.format(val=val, unit=nv.unit)
        else:
            status = "high"
            reason = high_msg.format(val=val, unit=nv.unit)

        return NutrientIndicator(
            nutrient=nutrient_key,
            label=label,
            value=val,
            unit=nv.unit,
            status=status,
            reason=reason,
        )

    @staticmethod
    def _eval_positive(
        nutrient_key: str,
        label: str,
        nv: NutrientValue,
        beneficial_min: float,
        moderate_min: float,
        beneficial_msg: str,
        mod_msg: str,
        low_msg: str,
    ) -> NutrientIndicator:
        if not nv.available or nv.value is None:
            return NutrientIndicator(
                nutrient=nutrient_key,
                label=label,
                value=None,
                unit=nv.unit,
                status="unavailable",
                reason=f"{label} data is unavailable on the source label.",
            )

        val = nv.value
        if val >= beneficial_min:
            status = "beneficial"
            reason = beneficial_msg.format(val=val, unit=nv.unit)
        elif val >= moderate_min:
            status = "moderate"
            reason = mod_msg.format(val=val, unit=nv.unit)
        else:
            status = "low"
            reason = low_msg.format(val=val, unit=nv.unit)

        return NutrientIndicator(
            nutrient=nutrient_key,
            label=label,
            value=val,
            unit=nv.unit,
            status=status,
            reason=reason,
        )

    def assess(self, product: NormalizedProduct) -> NutritionalAssessment:
        """Produce a transparent, deterministic assessment for a normalized product."""
        n = product.nutrition

        indicators: List[NutrientIndicator] = [
            self._eval_threshold(
                "energy_kcal",
                "Calories / Energy",
                n.energy_kcal,
                low_max=120.0,
                moderate_max=300.0,
                low_msg="Low energy density ({val} {unit} per 100g/ml).",
                mod_msg="Moderate energy density ({val} {unit} per 100g/ml).",
                high_msg="High energy density ({val} {unit} per 100g/ml); watch portion size.",
            ),
            self._eval_positive(
                "protein_g",
                "Protein",
                n.protein_g,
                beneficial_min=10.0,
                moderate_min=5.0,
                beneficial_msg="Good source of protein ({val} {unit} per 100g/ml).",
                mod_msg="Moderate protein content ({val} {unit} per 100g/ml).",
                low_msg="Low protein content ({val} {unit} per 100g/ml).",
            ),
            self._eval_threshold(
                "carbohydrates_g",
                "Carbohydrates",
                n.carbohydrates_g,
                low_max=15.0,
                moderate_max=45.0,
                low_msg="Low carbohydrate content ({val} {unit} per 100g/ml).",
                mod_msg="Moderate carbohydrate content ({val} {unit} per 100g/ml).",
                high_msg="High total carbohydrates ({val} {unit} per 100g/ml); check sugar and fibre balance.",
            ),
            self._eval_threshold(
                "total_sugar_g",
                "Total Sugar",
                n.total_sugar_g,
                low_max=5.0,
                moderate_max=15.0,
                low_msg="Low total sugar ({val} {unit} per 100g/ml).",
                mod_msg="Moderate total sugar ({val} {unit} per 100g/ml).",
                high_msg="High total sugar ({val} {unit} per 100g/ml; above 15g/100g reference threshold).",
            ),
            self._eval_threshold(
                "added_sugar_g",
                "Added Sugar",
                n.added_sugar_g,
                low_max=2.5,
                moderate_max=10.0,
                low_msg="Low added sugar ({val} {unit} per 100g/ml).",
                mod_msg="Moderate added sugar ({val} {unit} per 100g/ml).",
                high_msg="High added sugar ({val} {unit} per 100g/ml; above 10g/100g reference threshold).",
            ),
            self._eval_threshold(
                "total_fat_g",
                "Total Fat",
                n.total_fat_g,
                low_max=3.0,
                moderate_max=17.5,
                low_msg="Low total fat ({val} {unit} per 100g/ml).",
                mod_msg="Moderate total fat ({val} {unit} per 100g/ml).",
                high_msg="High total fat ({val} {unit} per 100g/ml; above 17.5g/100g reference threshold).",
            ),
            self._eval_threshold(
                "saturated_fat_g",
                "Saturated Fat",
                n.saturated_fat_g,
                low_max=1.5,
                moderate_max=5.0,
                low_msg="Low saturated fat ({val} {unit} per 100g/ml).",
                mod_msg="Moderate saturated fat ({val} {unit} per 100g/ml).",
                high_msg="High saturated fat ({val} {unit} per 100g/ml; above 5g/100g reference threshold).",
            ),
            self._eval_threshold(
                "trans_fat_g",
                "Trans Fat",
                n.trans_fat_g,
                low_max=0.2,
                moderate_max=1.0,
                low_msg="Minimal or zero declared trans fat ({val} {unit} per 100g/ml).",
                mod_msg="Contains measurable trans fat ({val} {unit} per 100g/ml); limit intake.",
                high_msg="High trans fat ({val} {unit} per 100g/ml); best avoided.",
            ),
            self._eval_positive(
                "dietary_fibre_g",
                "Dietary Fibre",
                n.dietary_fibre_g,
                beneficial_min=6.0,
                moderate_min=3.0,
                beneficial_msg="High dietary fibre ({val} {unit} per 100g/ml).",
                mod_msg="Source of dietary fibre ({val} {unit} per 100g/ml).",
                low_msg="Low dietary fibre ({val} {unit} per 100g/ml).",
            ),
            self._eval_threshold(
                "sodium_mg",
                "Sodium",
                n.sodium_mg,
                low_max=120.0,
                moderate_max=600.0,
                low_msg="Low sodium ({val} {unit} per 100g/ml).",
                mod_msg="Moderate sodium ({val} {unit} per 100g/ml).",
                high_msg="High sodium ({val} {unit} per 100g/ml; above 600mg/100g reference threshold).",
            ),
        ]

        # Nutrients that count toward concerning/positive evaluation (carbohydrates alone is contextual)
        concern_keys = {
            "energy_kcal",
            "total_sugar_g",
            "added_sugar_g",
            "total_fat_g",
            "saturated_fat_g",
            "trans_fat_g",
            "sodium_mg",
        }
        concerning_values = [
            ind
            for ind in indicators
            if ind.nutrient in concern_keys and ind.status == "high"
        ]
        # Also include moderate trans fat as a caution
        for ind in indicators:
            if ind.nutrient == "trans_fat_g" and ind.status == "moderate":
                concerning_values.append(ind)

        positive_attributes = [ind for ind in indicators if ind.status == "beneficial"]
        # Low sugar/saturated fat/sodium/trans fat when available are also positive notes
        for ind in indicators:
            if ind.nutrient in {"total_sugar_g", "saturated_fat_g", "sodium_mg"} and ind.status == "low":
                positive_attributes.append(ind)

        unavailable_nutrients = [ind.label for ind in indicators if ind.status == "unavailable"]
        available_core_count = sum(
            1
            for ind in indicators
            if ind.nutrient in {"energy_kcal", "total_sugar_g", "total_fat_g", "saturated_fat_g", "sodium_mg", "protein_g", "dietary_fibre_g"}
            and ind.status != "unavailable"
        )

        # Ingredient & allergen inspection
        ingredient_flags: List[str] = []
        if product.ingredients_text:
            lower_ing = product.ingredients_text.lower()
            for pattern, msg in _NOTABLE_INGREDIENT_PATTERNS:
                if pattern in lower_ing:
                    ingredient_flags.append(msg)
        else:
            ingredient_flags.append("Ingredient list is unavailable in the source database.")

        if product.additives:
            ingredient_flags.append(
                f"Lists {len(product.additives)} food additive(s): {', '.join(product.additives[:8])}."
            )

        allergen_warnings: List[str] = []
        if product.allergens:
            allergen_warnings.append(f"Declared allergens: {', '.join(product.allergens)}.")
        if product.traces:
            allergen_warnings.append(f"May contain traces of: {', '.join(product.traces)}.")

        # Overall deterministic classification
        high_trans = any(
            ind.nutrient == "trans_fat_g" and ind.status == "high" for ind in indicators
        )
        high_count = len([ind for ind in concerning_values if ind.status == "high"])

        if available_core_count < 3:
            overall = "insufficient_data"
            overall_summary = (
                f"Only {available_core_count} of 7 core nutritional fields are available. "
                "Too many values are missing to provide a reliable overall assessment."
            )
        elif high_trans or high_count >= 3:
            overall = "high_concern"
            overall_summary = (
                f"Contains {high_count} high-concern nutritional indicator(s) per 100g/ml. "
                "Best consumed occasionally and in small portions."
            )
        elif high_count == 2:
            overall = "moderate_concern"
            overall_summary = (
                "Contains 2 nutrients above reference thresholds per 100g/ml. "
                "Moderate consumption is advisable."
            )
        elif high_count == 1:
            overall = "balanced_with_cautions"
            overall_summary = (
                "Mostly within moderate or low bands, with 1 nutrient above the high threshold."
            )
        else:
            if positive_attributes:
                overall = "favorable"
                overall_summary = (
                    "Available nutritional values stay within low-to-moderate thresholds with positive attributes."
                )
            else:
                overall = "balanced_with_cautions"
                overall_summary = (
                    "Available values fall in moderate ranges; check missing label fields if any."
                )

        if unavailable_nutrients:
            completeness_note = (
                f"Unavailable fields ({len(unavailable_nutrients)}): {', '.join(unavailable_nutrients)}. "
                "Missing values are not treated as zero."
            )
        else:
            completeness_note = "All tracked nutritional fields are available."

        return NutritionalAssessment(
            overall_assessment=overall,
            overall_summary=overall_summary,
            concerning_values=concerning_values,
            positive_attributes=positive_attributes,
            nutrient_breakdown=indicators,
            ingredient_flags=ingredient_flags,
            allergen_warnings=allergen_warnings,
            unavailable_nutrients=unavailable_nutrients,
            data_completeness_note=completeness_note,
            methodology=self.METHODOLOGY,
        )
