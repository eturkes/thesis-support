"""Fixed finite-binary64 arithmetic types; no R execution or full GF-04 proof credit."""
BINARY64_TYPES = {
    "GeneFunnel.Binary64.integer_representable":
        "forall (k : Nat), k < 2 ^ 53 -> GeneFunnel.Binary64.Representable (k : Rat)",
    "GeneFunnel.Binary64.nearest_exists":
        "exists round : Rat -> Rat, GeneFunnel.Binary64.Nearest round",
    "GeneFunnel.Binary64.nearest_monotone":
        "forall (round : Rat -> Rat), GeneFunnel.Binary64.Nearest round -> Monotone round",
    "GeneFunnel.Binary64.nearest_fixed":
        "forall (round : Rat -> Rat) (x : Rat), GeneFunnel.Binary64.Nearest round -> "
        "GeneFunnel.Binary64.Representable x -> round x = x",
    "GeneFunnel.Binary64.rounding_assumptions":
        "forall (round : Rat -> Rat) (declared : Nat) (cutoff : Rat), "
        "GeneFunnel.Binary64.Nearest round -> 0 < declared -> declared <= 2147483647 -> "
        "0 <= cutoff -> cutoff <= 1 -> GeneFunnel.Binary64.Representable cutoff -> "
        "GeneFunnel.Coverage.RoundingAssumptions round declared cutoff "
        "(1 / 4194304) ((declared : Rat) / 4503599627370496)",
    "GeneFunnel.Binary64.threshold_refines":
        "forall (round : Rat -> Rat) (declared minimum observed : Nat) (cutoff : Rat), "
        "GeneFunnel.Binary64.Nearest round -> 0 < declared -> declared <= 2147483647 -> "
        "0 <= cutoff -> cutoff <= 1 -> GeneFunnel.Binary64.Representable cutoff -> "
        "observed <= declared -> "
        "(GeneFunnel.Coverage.threshold round declared minimum "
        "(Nat.floor (round (cutoff * declared))) cutoff <= observed <-> "
        "GeneFunnel.Coverage.Accepted round declared minimum cutoff observed)",
    "GeneFunnel.Binary64.threshold_bounded":
        "forall (round : Rat -> Rat) (declared minimum : Nat) (cutoff : Rat), "
        "GeneFunnel.Binary64.Nearest round -> 0 < declared -> declared <= 2147483647 -> "
        "0 <= cutoff -> cutoff <= 1 -> GeneFunnel.Binary64.Representable cutoff -> "
        "GeneFunnel.Coverage.threshold round declared minimum "
        "(Nat.floor (round (cutoff * declared))) cutoff <= max minimum declared",
}
