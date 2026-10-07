"""Fixed scalar floor/count types; no R execution or full GF-04 proof credit."""
COUNT_TYPES = {
    "GeneFunnel.CountConversion.coerce_iff":
        "forall (x : Rat) (n : Nat), GeneFunnel.CountConversion.coerceCount x = some n <-> "
        "GeneFunnel.CountConversion.CountResult x n",
    "GeneFunnel.CountConversion.coerce_integer":
        "forall (n : Nat), n <= 2147483647 -> "
        "GeneFunnel.CountConversion.coerceCount (n : Rat) = some n",
    "GeneFunnel.CountConversion.floor_exact":
        "forall (round : Rat -> Rat) (x : Rat), GeneFunnel.Binary64.Nearest round -> "
        "0 <= x -> x <= 2147483647 -> "
        "GeneFunnel.CountConversion.floorValue round x = (Nat.floor x : Rat)",
    "GeneFunnel.CountConversion.threshold_value":
        "forall (round : Rat -> Rat) (declared minimum : Nat) (cutoff : Rat), "
        "GeneFunnel.Binary64.Nearest round -> 0 < declared -> declared <= 2147483647 -> "
        "minimum <= 2147483647 -> 0 <= cutoff -> cutoff <= 1 -> "
        "GeneFunnel.Binary64.Representable cutoff -> "
        "GeneFunnel.CountConversion.thresholdValue round declared minimum cutoff = "
        "(GeneFunnel.Coverage.threshold round declared minimum "
        "(Nat.floor (round (cutoff * declared))) cutoff : Rat)",
    "GeneFunnel.CountConversion.threshold_safe":
        "forall (round : Rat -> Rat) (declared minimum : Nat) (cutoff : Rat), "
        "GeneFunnel.Binary64.Nearest round -> 0 < declared -> declared <= 2147483647 -> "
        "minimum <= 2147483647 -> 0 <= cutoff -> cutoff <= 1 -> "
        "GeneFunnel.Binary64.Representable cutoff -> "
        "GeneFunnel.CountConversion.checkedThreshold round declared minimum cutoff = "
        "some (GeneFunnel.Coverage.threshold round declared minimum "
        "(Nat.floor (round (cutoff * declared))) cutoff)",
    "GeneFunnel.CountConversion.threshold_refines":
        "forall (word : GeneFunnel.Binary64Encoding.Word) (round : Rat -> Rat) "
        "(declared minimum observed : Nat) (cutoff : Rat), "
        "GeneFunnel.Binary64Encoding.decode word = some cutoff -> "
        "GeneFunnel.Binary64.Nearest round -> 0 < declared -> declared <= 2147483647 -> "
        "minimum <= 2147483647 -> 0 <= cutoff -> cutoff <= 1 -> observed <= declared -> "
        "((exists required : Nat, GeneFunnel.CountConversion.checkedThreshold round declared minimum "
        "cutoff = some required /\\ required <= observed) <-> "
        "GeneFunnel.Coverage.Accepted round declared minimum cutoff observed)",
}
