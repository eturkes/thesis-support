"""Fixed supporting theorem types; none grants proof credit to the whole GF-04 obligation."""
SUPPORTING_TYPES = {
    "GeneFunnel.Numerical.exact_mean_unchanged":
        "forall (xs : List Rat) (cap : Rat), xs ≠ [] -> "
        "(forall x, x ∈ xs -> x <= cap) -> "
        "GeneFunnel.Numerical.boundedMean (GeneFunnel.Spec.mean xs) cap = GeneFunnel.Spec.mean xs",
    "GeneFunnel.Numerical.bounded_below_count":
        "forall (xs : List Rat) (estimate cap : Rat), cap ∈ xs -> "
        "(GeneFunnel.Numerical.belowEstimated xs estimate cap).length <= xs.length - 1",
    "GeneFunnel.Numerical.maximum_below_count":
        "forall (xs : List Rat) (estimate : Rat) (hne : xs ≠ []), "
        "(GeneFunnel.Numerical.belowEstimated xs estimate (xs.max hne)).length <= xs.length - 1",
}
