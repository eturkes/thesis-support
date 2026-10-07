"""Fixed operand-local rounding types; no concrete arithmetic or full GF-04 proof credit."""
LOCAL_ROUNDING_TYPES = {
    "GeneFunnel.LocalRounding.nearest_on_exists":
        "exists round : Rat -> Option Rat, GeneFunnel.LocalRounding.NearestOn round /\\ "
        "forall x : Rat, Not (GeneFunnel.LocalRounding.Operand x) -> round x = none",
    "GeneFunnel.LocalRounding.completion_exists":
        "forall (round : Rat -> Option Rat), GeneFunnel.LocalRounding.NearestOn round -> "
        "exists total : Rat -> Rat, GeneFunnel.Binary64.Nearest total /\\ "
        "GeneFunnel.LocalRounding.AgreesOn round total",
    "GeneFunnel.LocalRounding.threshold_transfer":
        "forall (round : Rat -> Option Rat) (total : Rat -> Rat) (declared minimum : Nat) (cutoff : Rat), "
        "GeneFunnel.Binary64.Nearest total -> GeneFunnel.LocalRounding.AgreesOn round total -> "
        "0 < declared -> declared <= 2147483647 -> minimum <= 2147483647 -> "
        "0 <= cutoff -> cutoff <= 1 -> GeneFunnel.Binary64.Representable cutoff -> "
        "GeneFunnel.LocalRounding.threshold round declared minimum cutoff = "
        "GeneFunnel.CountConversion.checkedThreshold total declared minimum cutoff",
    "GeneFunnel.LocalRounding.threshold_safe":
        "forall (round : Rat -> Option Rat) (declared minimum : Nat) (cutoff : Rat), "
        "GeneFunnel.LocalRounding.NearestOn round -> 0 < declared -> declared <= 2147483647 -> "
        "minimum <= 2147483647 -> 0 <= cutoff -> cutoff <= 1 -> "
        "GeneFunnel.Binary64.Representable cutoff -> "
        "exists required : Nat, GeneFunnel.LocalRounding.threshold round declared minimum cutoff = some required /\\ "
        "required <= max minimum declared",
    "GeneFunnel.LocalRounding.threshold_refines":
        "forall (word : GeneFunnel.Binary64Encoding.Word) (round : Rat -> Option Rat) "
        "(declared minimum observed : Nat) (cutoff : Rat), "
        "GeneFunnel.Binary64Encoding.decode word = some cutoff -> "
        "GeneFunnel.LocalRounding.NearestOn round -> 0 < declared -> declared <= 2147483647 -> "
        "minimum <= 2147483647 -> 0 <= cutoff -> cutoff <= 1 -> observed <= declared -> "
        "((exists required : Nat, GeneFunnel.LocalRounding.threshold round declared minimum cutoff = some required "
        "/\\ required <= observed) <-> GeneFunnel.LocalRounding.Accepted round declared minimum cutoff observed)",
    "GeneFunnel.LocalRounding.threshold_local":
        "forall (first second : Rat -> Option Rat) (declared minimum : Nat) (cutoff : Rat), "
        "GeneFunnel.LocalRounding.NearestOn first -> "
        "(forall x : Rat, GeneFunnel.LocalRounding.Operand x -> first x = second x) -> "
        "0 < declared -> declared <= 2147483647 -> minimum <= 2147483647 -> "
        "0 <= cutoff -> cutoff <= 1 -> GeneFunnel.Binary64.Representable cutoff -> "
        "GeneFunnel.LocalRounding.threshold first declared minimum cutoff = "
        "GeneFunnel.LocalRounding.threshold second declared minimum cutoff",
}
